import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from teo import create_app
from teo.knowledge import account_sources, wallet, wallet_key


class SavedWalletTests(unittest.TestCase):
    def setUp(self):
        # Connect and forget also clear the local source profile.
        self.profile = Path(self.enterContext(TemporaryDirectory())) / "account-sources.json"
        self.enterContext(patch.object(account_sources, "path", return_value=self.profile))
        self.client = create_app().test_client()
        self.enterContext(patch("teo.wallet_routes.inventory.verify_permissions"))
        self.store = self.enterContext(patch("teo.wallet_routes.wallet_key"))
        self.fetch = self.enterContext(patch.object(wallet, "read_wallet"))
        self.fetch.return_value = {"coin": 899771}

    def post(self, action, **data):
        return self.client.post("/wallet/" + action, json=data,
                                headers={"Origin": "http://localhost", "X-TEO": "wallet"})

    def test_save_and_refresh(self):
        result = self.post("connect", key="fake-wallet-key")
        self.store.save.assert_called_once_with("fake-wallet-key")
        self.store.read.return_value = "fake-wallet-key"
        self.assertEqual(self.post("refresh").json, result.json)
        self.assertEqual(result.json, {"saved": True, "balances": {"coin": 899771}})

    def test_failed_validation(self):
        self.fetch.side_effect = wallet.WalletError("Rejected")
        self.assertEqual(self.post("connect", key="invalid").status_code, 400)
        self.store.save.assert_not_called()
        self.store.forget.assert_not_called()

    def test_missing_and_forget(self):
        self.store.read.return_value = None
        self.assertFalse(self.post("refresh").json["saved"])
        self.assertFalse(self.post("forget").json["saved"])
        self.store.forget.assert_called_once()
        self.fetch.assert_not_called()

    def test_saved_selection_lifecycle(self):
        account_sources.save("test", ["bank"], ["Example"])
        self.store.read.return_value = "test"
        self.assertEqual(self.post("sources").json["selection"]["characters"], ["Example"])
        self.assertTrue(self.profile.exists())
        self.post("forget")
        self.assertFalse(self.profile.exists())

    def test_one_time(self):
        self.post("import", key="fake-wallet-key")
        self.store.save.assert_not_called()

    def test_storage_error(self):
        self.store.save.side_effect = OSError("private data")
        response = self.post("connect", key="test-only")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private data", response.data)

    def test_cross_origin(self):
        for action in ("forget", "connect", "refresh"):
            self.assertEqual(self.client.post("/wallet/" + action, json={}).status_code, 403)
        self.assertFalse(self.store.mock_calls)

    @unittest.skipUnless(sys.platform == "win32", "Windows Credential Manager")
    def test_windows_round_trip(self):
        with patch.object(wallet_key, "TARGET", "TEO/tests/" + uuid4().hex):
            try:
                wallet_key.save("dummy-data")
                self.assertEqual(wallet_key.read(), "dummy-data")
                wallet_key.save("replacement")
                self.assertEqual(wallet_key.read(), "replacement")
            finally:
                wallet_key.forget()
            self.assertIsNone(wallet_key.read())
