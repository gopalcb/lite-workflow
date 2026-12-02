"""Render the browser-backed report returned to the main agent."""

import json
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from runner import Run


def concise_result(action: str, result: dict[str, Any]) -> dict[str, Any]:
    if action != "diagnostics" or not result.get("ok"):
        return result
    data = result["data"]
    response_failures = [
        entry
        for entry in data["requests"]
        if entry["phase"] == "failed" or entry.get("status", 0) >= 400
    ]
    return {
        "ok": True,
        "data": {
            "totals": data["totals"],
            "dropped": data["dropped"],
            "console": data["console"][-12:],
            "requests": data["requests"][-10:],
            "network_failures": response_failures[-10:],
            "page_errors": data["page_errors"][-8:],
            "dialogs": data["dialogs"][-5:],
        },
    }


def trace_arguments(step: dict[str, Any]) -> dict[str, Any]:
    args = {
        key: value
        for key, value in step.items()
        if key not in {"action", "origins", "artifact"}
    }
    if "value" in args and (
        step["action"] in {"fill", "type", "dialog"} or step.get("kind") == "value"
    ):
        args["value"] = "[provided value]"
    if "value" in args and (step["action"] == "navigate" or step.get("kind") == "url"):
        try:
            parts = urlsplit(args["value"])
            args["value"] = parts._replace(
                netloc=parts.netloc.rsplit("@", 1)[-1],
                query="",
                fragment="",
            ).geturl()
        except ValueError:
            args["value"] = "[invalid URL]"
    return args


def render_report(run: "Run") -> dict[str, Any]:
    checks = run.checks()
    assertions = [entry for entry in run.entries if entry["action"] == "assert"]
    errors = [entry for entry in run.entries if not entry["result"]["ok"]]
    screenshots = [
        str(run.path / entry["result"]["data"]["screenshot"])
        for entry in run.entries
        if entry["action"] == "screenshot" and entry["result"]["ok"]
    ]
    latest = next(
        (
            entry
            for entry in reversed(run.entries)
            if entry["action"] == "diagnostics" and entry["result"]["ok"]
        ),
        None,
    )
    diagnostic = (
        concise_result("diagnostics", latest["result"])["data"] if latest else {}
    )
    verdict = "not_evaluated"
    if any(check["status"] == "failed" for check in checks) or any(
        not item["arguments"].get("check_id")
        and item["result"].get("data", {}).get("pass") is False
        for item in assertions
    ):
        verdict = "failed"
    elif any(check["status"] == "unverified" for check in checks) or any(
        not item["result"]["ok"] for item in assertions
    ):
        verdict = "unverified"
    elif checks or any(
        item["result"].get("data", {}).get("pass") is True for item in assertions
    ):
        verdict = "passed"

    status = "completed" if run.interpretation and not run.notes else "partial"
    target = trace_arguments({"action": "navigate", "value": run.request.url})["value"]
    exact_report = run.path / "report.md"
    report = [
        f"# UI {run.request.mode} report",
        "",
        f"- Started at {run.started_at}",
        f"- Target {target}",
        f"- Model {run.model_id or 'unavailable'}",
        f"- Run {status}. Browser assertions {verdict}.",
        "",
        run.request.goal,
    ]
    if run.interpretation:
        report += ["", "## Local model interpretation", "", run.interpretation.summary]
        for item in run.interpretation.findings:
            evidence = ", ".join(f"#{number}" for number in item.evidence)
            report.append(f"- {item.detail} (Evidence {evidence})")
    if checks:
        report += ["", "## Requested checks", ""]
        for check in checks:
            evidence = ", ".join(f"#{number}" for number in check["evidence"])
            line = f"- **{check['status']}** · {check['id']} · {check['expected']}"
            report.append(f"{line} (Evidence {evidence})" if evidence else line)
    if assertions:
        report += ["", "## Assertion observations", ""]
        for entry in assertions:
            result = entry["result"]
            data = result.get("data", {})
            if result["ok"]:
                expected = json.dumps(data.get("expected"), ensure_ascii=False)
                actual = json.dumps(data.get("actual"), ensure_ascii=False)
                report.append(
                    f"- #{entry['id']} · {data['kind']} · "
                    f"{'pass' if data['pass'] else 'fail'} · expected {expected} · observed {actual}"
                )
    if latest:
        report += [
            "",
            "## Browser diagnostics",
            "",
            (
                f"Evidence #{latest['id']} records {diagnostic['totals']['console']} console "
                f"messages, {diagnostic['totals']['requests']} network events, "
                f"{diagnostic['totals']['page_errors']} uncaught errors, and "
                f"{diagnostic['totals']['dialogs']} dialogs."
            ),
        ]
        for error in diagnostic["page_errors"][-5:]:
            report.append(f"- Browser error · {error['text']}")
        for entry in diagnostic["network_failures"][-5:]:
            code = entry.get("status") or entry.get("error")
            report.append(f"- Network · {entry['method']} {entry['url']} · {code}")
        for entry in diagnostic["console"][-5:]:
            report.append(f"- Console {entry['level']} · {entry['text']}")
        if any(diagnostic["dropped"].values()):
            report.append(
                "- Some earlier browser events aged out of the capture buffer."
            )
    if errors or run.notes:
        report += ["", "## Run issues", ""]
        report += [f"- {note}" for note in run.notes]
        report += [
            f"- Evidence #{entry['id']} · {entry['action']} · {entry['result'].get('error')}"
            for entry in errors
        ]
    reproduced = [
        entry for entry in run.entries if entry["source"] in {"caller", "model"}
    ]
    if reproduced or run.request.reproduction_steps:
        report += ["", "## Reproduction", ""]
        report.extend(f"- {step}" for step in run.request.reproduction_steps)
        if reproduced:
            report += ["", "Executed browser actions in order", ""]
            for entry in reproduced:
                args = entry["arguments"]
                arguments = json.dumps(args, ensure_ascii=False) if args else ""
                report.append(
                    f"- #{entry['id']} · {entry['action']} {arguments}".rstrip()
                )
    if run.interpretation and run.interpretation.next_actions:
        report += ["", "## Follow-up", ""]
        report.extend(f"- {action}" for action in run.interpretation.next_actions)
    report += ["", "## Artifacts", ""]
    if run.evidence_path.exists():
        report.append(f"- [Browser evidence]({run.evidence_path})")
    report.extend(
        f"- [Screenshot {i}]({file})" for i, file in enumerate(screenshots, 1)
    )
    report_text = "\n".join(report) + "\n"
    exact_report.write_text(report_text, encoding="utf-8")
    return {
        "run_id": run.path.name,
        "status": status,
        "verdict": verdict,
        "model": run.model_id,
        "checks": checks,
        "report_path": str(exact_report),
        "report": report_text,
        "evidence_path": str(run.evidence_path) if run.evidence_path.exists() else None,
        "screenshots": screenshots,
    }
