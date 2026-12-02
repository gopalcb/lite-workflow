"""Exercise project theme generation, guarded saves, and failed retries."""

import json
import tempfile
import unittest
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import patch

import httpx

import selector
from app import create_app
from app.services.indexing import DEFAULT_MODEL, LocalModel, publish_theme
from app.services.project_state import STATE_FILE, read_theme, write_atomic
from app.services.selection import SelectionSession


class ThemeIndexingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("tool_call_log.DATA", self.project / "logs"))
        self.library = selector.ThemeLibrary(selector.THEME_ROOT)
        self.session = SelectionSession(call_id="test-call")
        self.app = create_app(
            self.library, self.session, self.project, self.project / "history.sqlite3",
        )
        self.client = self.app.test_client()
        self.url = f"/pick/{self.session.token}"
        self.theme = next(iter(self.library.discover().values()))

    def wait_for(self, status: str) -> dict:
        until = monotonic() + 5
        while monotonic() < until:
            state = self.client.get(f"{self.url}/status").json
            if state["status"] == status:
                return state
            sleep(.015)
        self.fail(f"Expected {status}. Latest status: {state}")

    def mock_model(self, handler) -> None:
        original = LocalModel.__init__

        def connect(model: LocalModel, project: Path) -> None:
            original(model, project)
            model.client.close()
            self.assertEqual(str(model.client.base_url), "http://127.0.0.1:8080/v1/")
            model.client = httpx.Client(
                base_url="http://127.0.0.1:8080/v1",
                transport=httpx.MockTransport(handler),
            )

        self.enterContext(patch.object(LocalModel, "__init__", connect))

    def test_indexing_replaces_legacy_assets_and_writes_one_entry_per_component(self) -> None:
        calls = []

        def describe(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/v1/chat/completions")
            self.assertEqual(request.url.host, "127.0.0.1")
            data = json.loads(request.content)
            calls.append(json.loads(data["messages"][1]["content"]))
            self.assertIn("Omit selectors", data["messages"][0]["content"])
            response = {"usage": "Display a focused task."}
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(response)}}]})

        self.mock_model(describe)
        gallery = self.client.get(f"{self.url}/")
        self.assertIn(self.theme.name, gallery.text)
        self.assertIn('data-background="slate"', gallery.text)
        preview = self.client.get(f"{self.url}/preview/{self.theme.id}")
        self.assertEqual(preview.status_code, 200)
        self.assertNotIn("ⓘ INFO", gallery.text)
        self.assertNotIn("ⓘ INFO", preview.text)
        self.assertEqual(
            self.client.post(
                f"{self.url}/save", json={"theme_id": self.theme.id},
                headers={"Origin": "https://example.org"},
            ).status_code,
            403,
        )
        self.assertEqual(self.client.post(f"{self.url}/save", json={"theme_id": "../outside"}).status_code, 404)
        legacy = self.project / "project-theme" / "old-version"
        legacy.mkdir(parents=True)
        (legacy / "old.css").write_text("old theme", encoding="utf-8")
        for _ in range(2):
            response = self.client.post(f"{self.url}/save", json={"theme_id": self.theme.id})
            self.assertEqual(response.status_code, 202)
            self.assertEqual(response.json["url"], f"{self.url}/indexing")

        state = self.wait_for("submitted")
        self.assertEqual(state["model_name"], DEFAULT_MODEL["id"])
        self.assertNotIn("logs", state)
        logs = self.client.get(f"{self.url}/status?logs=1").json["logs"]
        self.assertTrue(any("Sending Textbox" in event["message"] for event in logs))
        self.assertTrue(any("response received in" in event["message"] for event in logs))
        self.assertTrue(any("Textbox usage" in event["message"] for event in logs))
        self.assertIn("Saved project assets and project-theme-indexing.md.", logs[-1]["message"])
        heading = f"Indexing {self.theme.name} (Local model: {DEFAULT_MODEL['id']})"
        indexing = self.client.get(f"{self.url}/indexing")
        self.assertIn(f"<title>{heading}</title>", indexing.text)
        self.assertNotIn("Codex opened this selector", indexing.text)
        self.assertEqual(state["completed"], len(self.library.components))
        self.assertEqual(len(calls), len(self.library.components))
        self.assertEqual([item["component"] for item in calls], [label for _, label in self.library.components])
        for item in calls:
            self.assertTrue(all(name.startswith("components/") for name in item["sources"]))
        theme = read_theme(self.project)
        self.assertEqual(theme, state["selection"]["theme"])
        self.assertIn("data-mode=", Path(theme["shell"]).read_text())
        index = Path(theme["index"]).read_text()
        entries = index.split("## Component inventory\n\n")[1].splitlines()
        self.assertEqual(len(entries), len(self.library.components))
        self.assertIn("- **Button** — Display a focused task.", index)
        self.assertIn("[Component files](project-theme/components/button/)", index)
        self.assertNotIn("Example selectors", index)
        self.assertNotIn("Verification —", index)
        destination = self.project / "project-theme"
        self.assertEqual(Path(theme["directory"]), destination.resolve())
        self.assertTrue((destination / "fonts/jost/Jost.ttf").is_file())
        self.assertTrue((destination / "components/button/button.html").is_file())
        self.assertFalse(legacy.exists())

    def test_publish_restores_existing_theme_when_state_write_fails(self) -> None:
        root = self.project / "project-theme"
        root.mkdir()
        (root / "theme.css").write_text("previous", encoding="utf-8")
        staged = self.project / "staging" / "theme"
        staged.mkdir(parents=True)
        (staged / "theme.css").write_text("replacement", encoding="utf-8")
        index = self.project / "project-theme-indexing.md"
        index.write_text("Existing index.", encoding="utf-8")

        def fail_state_write(path: Path, data: bytes) -> None:
            if path == self.project / STATE_FILE:
                raise PermissionError("State is read only.")
            write_atomic(path, data)

        with patch("app.services.indexing.write_atomic", side_effect=fail_state_write):
            with self.assertRaises(PermissionError):
                publish_theme(root, staged, index, "Replacement index.", {})

        self.assertEqual((root / "theme.css").read_text(), "previous")
        self.assertEqual(index.read_text(), "Existing index.")

    def test_failed_run_preserves_project_files_and_can_retry(self) -> None:
        calls = []

        def describe(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            if len(calls) == 1:
                raise httpx.ConnectError("Offline", request=request)
            result = {"usage": "Display a focused task."}
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(result)}}]})

        self.mock_model(describe)
        index = self.project / "project-theme-indexing.md"
        index.write_text("Existing index.", encoding="utf-8")
        config = self.project / ".codex/custom-tools/playwright-ui-tool/config.yaml"
        config.parent.mkdir(parents=True)
        config.write_text(
            "model:\n  id: local/retry-model\n  base_url: http://127.0.0.1:8080/v1\n"
            "  timeout_seconds: 15\n"
        )
        for status in ("failed", "submitted"):
            self.client.post(f"{self.url}/save", json={"theme_id": self.theme.id})
            state = self.wait_for(status)
            self.assertEqual(state["model_name"], "local/retry-model")
            if status == "failed":
                logs = self.client.get(f"{self.url}/status?logs=1").json["logs"]
                self.assertIn("Indexing failed", logs[-1]["message"])
                self.assertEqual(index.read_text(), "Existing index.")
                self.assertIsNone(read_theme(self.project))
                self.assertFalse((self.project / "project-theme").exists())
        self.assertIn("Component inventory", index.read_text())
