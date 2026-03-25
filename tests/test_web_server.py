import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.web_server import app


class WebServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json().get("ok"))

    def test_inbox_query_uses_search(self):
        with patch("app.web_server.search_inbox", return_value=[{"id": "1"}]):
            response = self.client.get("/api/inbox", params={"query": "test", "max_items": 20})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

    def test_ai_status_when_ollama_offline(self):
        with patch("app.web_server.requests.get", side_effect=RuntimeError("offline")):
            response = self.client.get("/api/ai/status")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["ok"])
        self.assertIn("model", payload)

    def test_mailbox_context(self):
        response = self.client.get("/api/mailbox")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("exchange_email", payload)
        self.assertIn("exchange_user", payload)

    def test_mailboxes_list(self):
        response = self.client.get("/api/mailboxes")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("default_mailbox_id", payload)
        self.assertIn("items", payload)
        self.assertIsInstance(payload["items"], list)


if __name__ == "__main__":
    unittest.main()
