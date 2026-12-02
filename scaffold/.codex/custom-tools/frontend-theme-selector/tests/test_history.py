"""Verify that drafts persist and only an explicit finalization reaches MCP."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import selector
from app import create_app
from app.services.selection import SelectionSession
from app.services.themes import Theme
from tool_call_log import start


class SelectionHistoryTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("tool_call_log.DATA", self.root))
        self.theme = Theme("example", "Example", "1", "", self.root)
        self.database = self.root / "drafts.sqlite3"
        self.default = self.root / "default.json"

    def session(self):
        state = SelectionSession(call_id=start("frontend_theme_selector", action="open_selector"))
        app = create_app({self.theme.id: self.theme}, state, self.default, self.database)
        return state, app.test_client(), f"/pick/{state.token}"

    def test_draft_survives_session_and_only_finalization_publishes(self):
        first, client, url = self.session()
        draft = {"elements": [], "other_instruction": "Keep this note.", "set_default": True}
        response = client.post(f"{url}/themes/example/submit", json=draft)
        self.assertEqual(response.status_code, 201)
        record_id = response.json["selection_id"]
        self.assertFalse(first.ready.is_set())
        self.assertFalse(self.default.exists())

        second, client, url = self.session()
        response = client.post(
            f"{url}/finalize", json={"selection_id": record_id},
            headers={"Origin": "https://example.org"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(second.ready.is_set())
        response = client.post(f"{url}/finalize", json={"selection_id": record_id})
        self.assertEqual(response.json, {"status": "submitted"})
        self.assertTrue(second.ready.is_set())
        self.assertEqual(second.result["other_instruction"], "Keep this note.")
        self.assertEqual(second.finalized_id, record_id)
        self.assertEqual(json.loads(self.default.read_text())["theme_id"], self.theme.id)
        entries = json.loads((self.root / "frontend_theme_selector.json").read_text())
        self.assertEqual(entries[-1]["id"], second.call_id)
        self.assertEqual(entries[-1]["selection_record_id"], record_id)
        self.assertEqual(entries[-1]["output"], second.result)
