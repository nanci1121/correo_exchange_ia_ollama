import importlib
import os
import unittest
from unittest.mock import patch


class SettingsTests(unittest.TestCase):
    def test_normalize_exchange_server_from_url(self):
        from config import settings

        self.assertEqual(
            settings._normalize_exchange_server("https://mail.huayicompressor.es/EWS/Exchange.asmx"),
            "mail.huayicompressor.es",
        )

    def test_build_exchange_user_from_domain_and_user(self):
        with patch.dict(
            os.environ,
            {
                "usuario_exchange": "7766",
                "dominio_exchange": "cc.local",
                "EXCHANGE_USER": "",
                "EXCHANGE_DOMAIN": "",
            },
            clear=False,
        ):
            from config import settings

            importlib.reload(settings)
            self.assertEqual(settings._build_exchange_user(), "cc\\7766")

    def test_build_exchange_email_fallback(self):
        with patch.dict(
            os.environ,
            {
                "usuario_exchange": "cc\\7766",
                "EXCHANGE_USER": "",
                "EXCHANGE_EMAIL": "",
                "exchange_email": "",
                "MAIL_DOMAIN": "huayicompressor.es",
            },
            clear=False,
        ):
            from config import settings

            importlib.reload(settings)
            self.assertEqual(settings._build_exchange_email(), "7766@huayicompressor.es")


if __name__ == "__main__":
    unittest.main()
