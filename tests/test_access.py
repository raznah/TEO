import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge import wallet
from teo.reasoning.wallet import plan


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(coin=500000, volatile=5000, karma=10000, unbound=5000,
                         gifts=0, agents=0, reserve=0, access=["PathOfFire"])
        self.bids = dict.fromkeys(wallet.ITEMS, 100000)

    def test_expansion_without_episode(self):
        result = plan(self.data, self.bids)
        self.assertIsNone(result["best"])
        self.assertEqual(len(result["restricted"]), 3)
        self.assertTrue(all(row["locked"] for row in result["restricted"]))

    def test_season_three(self):
        self.data["access"] = ["HeartOfThorns", "S3"]
        result = plan(self.data, self.bids)
        self.assertEqual({r["zone"] for r in result["options"]}, {"fen", "ember"})

    def test_no_inference(self):
        for access in ([], ["S4"], ["PathOfFire", "S3"], ["HeartOfThorns", "S4"]):
            self.assertFalse(plan(dict(self.data, access=access), self.bids)["options"])

    def test_season_four(self):
        self.data["access"] = ["PathOfFire", "S4"]
        self.assertEqual(plan(self.data, self.bids)["best"]["zone"], "istan")

    def test_choices(self):
        client = create_app().test_client()
        for path in ("/wallet", "/exchange"):
            view = client.get(path).data
            self.assertNotIn(b'class="content-choice"', view)
            self.assertIn(b'/settings#content-access', view)
            self.assertIn(b'/settings#account', view)
            self.assertNotIn(b'id="forget"', view)
        page = client.get("/settings").data
        self.assertEqual(page.count(b'class="content-choice"'), 11)
        self.assertNotIn(b'class="content-choice" checked', page)

    @patch.object(wallet, "read_wallet", return_value={"coin": 5})
    @patch.object(wallet, "build_opener")
    def test_import_only_reads_wallet(self, opener, _):
        response = create_app().test_client().post("/wallet/import",
            json={"key": "dummy", "overview": True},
            headers={"Origin": "http://localhost", "X-TEO": "wallet"})
        self.assertEqual(response.json, {"coin": 5})
        opener.assert_not_called()
