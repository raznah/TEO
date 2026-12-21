import json
import unittest
from unittest.mock import patch
from teo import create_app
from teo.knowledge import wallet
from teo.reasoning.wallet import plan


class WalletTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()
        self.headers = {"Origin": "http://localhost", "X-TEO": "wallet"}
        self.data = dict(coin=25000, karma=8050, volatile=2500, unbound=5000,
                         gifts=0, agents=0, reserve=0)
        self.bids = dict.fromkeys(wallet.ITEMS, 2500)

    @patch.object(wallet, "build_opener")
    def test_import(self, opener):
        request = opener.return_value.open
        request.return_value.__enter__.return_value.read.return_value = json.dumps([
            {"id": 1, "value": 23456}, {"id": 45, "value": 1250},
            {"id": 2, "value": 70}, {"id": 999, "value": 10},
            {"id": 3, "value": 7}, {"id": 23, "value": 8}, {"id": 34, "value": 9},
            {"id": 25, "value": 10}, {"id": 27, "value": 11}])
        token = "test-token-only"
        response = self.client.post("/wallet/import", headers=self.headers, json={"key": token})
        self.assertEqual(response.json, dict(coin=23456, karma=70, volatile=1250, unbound=0,
                                             laurels=7, shards=8, contracts=9, geodes=10, crests=11))
        req = request.call_args.args[0]
        self.assertEqual(req.full_url, "https://api.guildwars2.com/v2/account/wallet")
        self.assertEqual(req.get_header("Authorization"), "Bearer " + token)
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_origin_and_validation(self):
        self.assertEqual(self.client.post("/wallet/import", json={}).status_code, 403)
        self.assertEqual(self.client.post("/wallet/plan", headers=self.headers,
                         json=dict(self.data, coin=-1)).status_code, 400)
        self.assertEqual(self.client.get("/wallet", base_url="http://external.example").status_code, 403)

    def test_reserve_and_fees(self):
        result = plan(self.data, self.bids, reserve=15000, focus="Volatile Magic")
        row = result["best"]
        self.assertEqual((row["qty"], row["cost"], row["spend"]), (1, 10000, 250))
        self.assertEqual(row["net"], sum(wallet.YIELDS["shipments"]["items"].values()) * 2500 * 85 // 100000 - 10000)

    def test_season_and_tiers(self):
        self.assertFalse(plan(self.data, self.bids, focus="Karma")["options"])
        row = plan(self.data, self.bids, True, focus="Karma")["best"]
        self.assertEqual((row["qty"], row["spend"]), (11, 8050))
        self.assertIsNone(plan(self.data, self.bids, True, 100, focus="Karma")["best"])

    def test_shopping_limits(self):
        self.assertEqual(plan(dict(self.data, karma=999999), {}, agents_used=4)["maps"], 2)
        result = plan(self.data, {}, focus="Unbound Magic")
        self.assertEqual(sorted(r["qty"] for r in result["options"]), [2, 4])
        self.assertIsNone(result["best"])

    def test_no_loss_suggestion(self):
        self.assertIsNone(plan(self.data, dict.fromkeys(wallet.ITEMS, 1))["best"])

    @patch.object(wallet, "prices", return_value=({}, None))
    def test_offline(self, prices):
        response = self.client.post("/wallet/plan", headers=self.headers, json=self.data)
        self.assertIn(b"Trading Post unavailable", response.data)

    @patch.object(wallet, "build_opener")
    def test_timeout_redacted(self, opener):
        opener.return_value.open.side_effect = TimeoutError("test-secret")
        response = self.client.post("/wallet/import", headers=self.headers, json={"key": "test-secret"})
        self.assertEqual(response.status_code, 400)
        self.assertNotIn(b"test-secret", response.data)
