import json
import unittest
from unittest.mock import patch

from mcp_server import exchange_mcp


class MCPToolsTests(unittest.TestCase):
    def test_get_inbox_success(self):
        fake_emails = [{"id": "1", "asunto": "Test"}, {"id": "2", "asunto": "Otro"}]
        with patch("mcp_server.exchange_mcp.fetch_inbox", return_value=fake_emails):
            payload = json.loads(exchange_mcp.get_inbox(32))

        self.assertIsInstance(payload, list)
        self.assertEqual(len(payload), 2)
        self.assertEqual(payload[0]["id"], "1")

    def test_get_inbox_error(self):
        with patch("mcp_server.exchange_mcp.fetch_inbox", side_effect=RuntimeError("boom")):
            payload = json.loads(exchange_mcp.get_inbox(32))

        self.assertIn("error", payload)

    def test_save_draft_success(self):
        fake_result = {"ok": True, "draft_id": "abc"}
        with patch("mcp_server.exchange_mcp.create_draft", return_value=fake_result):
            payload = json.loads(exchange_mcp.save_draft("a@b.com", "Hola", "Texto"))

        self.assertTrue(payload["ok"])
        self.assertEqual(payload["draft_id"], "abc")

    def test_search_emails_success(self):
        with patch(
            "mcp_server.exchange_mcp.search_inbox",
            return_value=[{"id": "1", "asunto": "resultado"}],
        ):
            payload = json.loads(exchange_mcp.search_emails("res", 20))

        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["asunto"], "resultado")


if __name__ == "__main__":
    unittest.main()
