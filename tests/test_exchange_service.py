import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from mcp_server import exchange_service


class ExchangeServiceTests(unittest.TestCase):
    def test_fetch_inbox_maps_fields(self):
        dt = datetime(2026, 3, 25, 8, 0, tzinfo=timezone.utc)
        item = SimpleNamespace(
            id="id-1",
            changekey="ck-1",
            subject="Asunto",
            sender="Remitente <a@b.com>",
            datetime_received=dt,
            is_read=False,
            has_attachments=True,
        )

        account = MagicMock()
        account.inbox.all.return_value.order_by.return_value.only.return_value.__getitem__.return_value = [item]

        with patch("mcp_server.exchange_service.get_account", return_value=account):
            result = exchange_service.fetch_inbox(10)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], "id-1")
        self.assertEqual(result[0]["tiene_adjuntos"], True)

    def test_inbox_total_count(self):
        account = MagicMock()
        account.inbox.total_count = 69

        with patch("mcp_server.exchange_service.get_account", return_value=account):
            total = exchange_service.inbox_total_count()

        self.assertEqual(total, 69)


if __name__ == "__main__":
    unittest.main()
