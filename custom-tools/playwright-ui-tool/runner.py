"""Run the caller's browser steps, delegate observations to MLX, and save evidence."""

import asyncio
import json
import tempfile
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from local_model import Interpretation, ModelOutputError, decide
from playwright_client import PlaywrightBrowser, launch_browser
from pydantic import ValidationError
from report import concise_result, render_report, trace_arguments
from schema import ROOT, BrowserStep, Config, RunContext, load_config, local_origin
from yaml import YAMLError


class Run:
    def __init__(self, request: RunContext) -> None:
        self.request = request
        root = ROOT / "artifacts"
        root.mkdir(mode=0o700, exist_ok=True)
        self.path = Path(tempfile.mkdtemp(prefix="ui-", dir=root))
        self.evidence_path = self.path / "evidence.jsonl"
        self.entries: list[dict[str, Any]] = []
        self.notes: list[str] = []
        self.interpretation: Interpretation | None = None
        self.criterion_ids = {criterion.id for criterion in request.criteria}
        self.model_id: str | None = None
        self.started_at = datetime.now(UTC).isoformat()

    def validate_steps(self, steps: Sequence[BrowserStep]) -> None:
        for step in steps:
            if step.check_id and (
                step.action != "assert" or step.check_id not in self.criterion_ids
            ):
                raise ValueError(
                    "check_id must refer to a supplied criterion and be used on assert."
                )

    async def probe(
        self, browser: PlaywrightBrowser, step: dict[str, Any], source: str
    ) -> dict[str, Any]:
        evidence_id = len(self.entries) + 1
        action = step["action"]
        if action == "screenshot":
            step = {
                **step,
                "artifact": str(self.path / f"screenshot-{evidence_id:03}.png"),
            }
        result = await browser.call(step)
        entry = {
            "id": evidence_id,
            "source": source,
            "action": action,
            "arguments": trace_arguments(step),
            "result": result,
        }
        self.entries.append(entry)
        with self.evidence_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return result

    async def steps(
        self, browser: PlaywrightBrowser, steps: Sequence[BrowserStep], source: str
    ) -> None:
        for step in steps:
            arguments = step.model_dump(exclude_none=True, exclude_defaults=True)
            if step.viewport is not None:
                arguments["viewport"] = step.viewport.model_dump()
            await self.probe(browser, arguments, source)

    def checks(self) -> list[dict[str, Any]]:
        checks = []
        for criterion in self.request.criteria:
            evidence = [
                entry
                for entry in self.entries
                if entry["action"] == "assert"
                and entry["arguments"].get("check_id") == criterion.id
            ]
            results = [entry["result"] for entry in evidence]
            if any(result.get("data", {}).get("pass") is False for result in results):
                status = "failed"
            elif results and all(
                result.get("data", {}).get("pass") is True for result in results
            ):
                status = "passed"
            else:
                status = "unverified"
            checks.append(
                {
                    "id": criterion.id,
                    "expected": criterion.expected,
                    "status": status,
                    "evidence": [entry["id"] for entry in evidence],
                }
            )
        return checks

    def model_state(self, feedback: str | None) -> dict[str, Any]:
        checks = self.checks()
        latest = {}
        for entry in self.entries:
            if entry["action"] in {"snapshot", "diagnostics"}:
                latest[entry["action"]] = {
                    **entry,
                    "result": concise_result(entry["action"], entry["result"]),
                }

        if (
            self.request.steps
            and checks
            and all(check["status"] == "passed" for check in checks)
        ):
            evidence = latest.get("diagnostics", {})
            diagnostics = evidence.get("result", {}).get("data") or {}
            return {
                "scripted_checks_complete": True,
                "goal": self.request.goal,
                "mode": self.request.mode,
                "context": self.request.context,
                "checks": checks,
                "diagnostics": {
                    "evidence": evidence.get("id"),
                    "console": [
                        f"{item['level']} · {item['text']}"
                        for item in diagnostics.get("console", [])[-4:]
                    ],
                    "page_errors": [
                        item["text"] for item in diagnostics.get("page_errors", [])[-4:]
                    ],
                    "network_failures": [
                        f"{item['method']} {item['url']} · {item.get('status') or item.get('error')}"
                        for item in diagnostics.get("network_failures", [])[-4:]
                    ],
                },
                "decision_feedback": feedback,
            }

        observations = []
        remaining = 4900
        for entry in reversed(self.entries[-16:]):
            if entry["action"] in {"snapshot", "diagnostics"}:
                continue
            summary = json.dumps(entry, ensure_ascii=False)
            if len(summary) > remaining:
                continue
            observations.append(entry)
            remaining -= len(summary)

        task = self.request.model_dump(exclude={"steps"}, exclude_none=True)
        task["url"] = trace_arguments(
            {"action": "navigate", "value": self.request.url}
        )["value"]
        return {
            "task": task,
            "checks": checks,
            "recent_observations": list(reversed(observations)),
            "latest_browser_state": latest,
            "evidence_index": [
                {
                    "id": entry["id"],
                    "action": entry["action"],
                    "ok": entry["result"]["ok"],
                }
                for entry in self.entries[-30:]
            ],
            "decision_feedback": feedback,
        }

    async def explore(self, browser: PlaywrightBrowser, config: Config) -> None:
        feedback = None
        invalid_decisions = 0
        async with httpx.AsyncClient(trust_env=False, follow_redirects=False) as client:
            for _ in range(config.run.max_model_turns):
                try:
                    decision = await decide(
                        client, config.model, self.model_state(feedback)
                    )
                    self.validate_steps(decision.steps)
                    if decision.report is not None:
                        used = {
                            e
                            for finding in decision.report.findings
                            for e in finding.evidence
                        }
                        if any(e < 1 or e > len(self.entries) for e in used):
                            raise ValueError("Report cited unknown evidence IDs.")
                        self.interpretation = decision.report
                        return
                except (ModelOutputError, ValueError) as exc:
                    feedback = str(exc)
                    invalid_decisions += 1
                    if invalid_decisions >= 3:
                        self.notes.append(
                            "The local model made three consecutive invalid decisions."
                        )
                        self.notes.append(feedback)
                        return
                    continue

                feedback = None
                invalid_decisions = 0
                await self.steps(browser, decision.steps, "model")
                await self.observe(browser)

        self.notes.append(
            "The local model hit the decision limit before completing a report."
        )
        if feedback:
            self.notes.append(feedback)

    async def collect_final_evidence(self, browser: PlaywrightBrowser) -> None:
        try:
            async with asyncio.timeout(20):
                for action in (
                    "diagnostics",
                    "snapshot",
                    "screenshot",
                    "mutations",
                    "animation",
                ):
                    await self.probe(browser, {"action": action}, "automatic")
        except (RuntimeError, TimeoutError) as exc:
            self.notes.append(str(exc) or "Final browser evidence capture timed out.")

    async def observe(self, browser: PlaywrightBrowser) -> None:
        await self.probe(browser, {"action": "snapshot"}, "automatic")
        await self.probe(browser, {"action": "diagnostics"}, "automatic")

    async def execute(self) -> dict[str, Any]:
        try:
            config = load_config()
            self.model_id = config.model.id
            self.validate_steps(self.request.steps)
            origins = sorted(
                {
                    local_origin(self.request.url),
                    *(local_origin(origin) for origin in self.request.allowed_origins),
                }
            )
            if local_origin(config.model.base_url, literal_ip=True) in origins:
                raise ValueError(
                    "Use an application origin separate from the model endpoint."
                )
            async with asyncio.timeout(config.run.timeout_seconds) as deadline:
                async with launch_browser(
                    config.browser, self.request.viewport, origins
                ) as browser:
                    setup = await self.probe(
                        browser,
                        {
                            "action": "setup",
                            "origins": origins,
                            "viewport": self.request.viewport.model_dump(),
                        },
                        "automatic",
                    )
                    if not setup["ok"]:
                        raise RuntimeError(setup.get("error", "Browser setup failed."))
                    try:
                        navigation = await self.probe(
                            browser,
                            {
                                "action": "navigate",
                                "value": self.request.url,
                            },
                            "automatic",
                        )
                        if not navigation["ok"]:
                            raise RuntimeError(
                                "The browser could not open the target. See navigation evidence."
                            )
                        await self.observe(browser)
                        if self.request.steps:
                            await self.steps(browser, self.request.steps, "caller")
                            await self.observe(browser)
                        await self.explore(browser, config)
                    except RuntimeError as exc:
                        self.notes.append(str(exc))
                    finally:
                        if not deadline.expired():
                            await self.collect_final_evidence(browser)
        except (ValidationError, YAMLError):
            self.notes.append("Tool configuration is invalid. Check config.yaml.")
        except TimeoutError:
            self.notes.append(
                "The run reached its time limit; the report includes collected evidence."
            )
        except (RuntimeError, ValueError) as exc:
            self.notes.append(str(exc))
        except Exception as exc:  # noqa: BLE001 - return already captured evidence on transport failure
            self.notes.append(
                f"The local browser or tool transport stopped ({type(exc).__name__})."
            )
        return render_report(self)
