import unittest
from unittest.mock import patch
from teo import create_app
from teo.knowledge import wallet
from teo.reasoning.exchange import exchange, allocate


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.data = dict.fromkeys(wallet.FIELDS.values(), 0)
        self.data.update(coin=50000, reserve=10000, gifts=0, agents=0, exchange=True,
                         access=["PathOfFire","S4","HeartOfThorns","S3"], focus="all",
                         lockprice=26, contractsloot=0, crestsloot=0, geodesloot=0)
        self.bids = dict.fromkeys(wallet.ITEMS, 2500)

    def test_shared_budget(self):
        self.data.update(volatile=50000, unbound=50000, geodes=50000, geodesloot=5000)
        result = exchange(self.data, self.bids, False)
        self.assertEqual(result["cost"] + result["left"], 40000)
        self.assertGreaterEqual(result["left"], 0)
        self.assertGreaterEqual(result["total"], max(r["net"] or 0 for r in result["options"]))

    def test_two_vendors(self):
        self.data.update(unbound=1250, focus="Unbound Magic")
        rows = exchange(self.data, self.bids, False)["picks"]
        self.assertTrue(rows)
        self.assertLessEqual(sum(p["spend"] for p in rows), 1250)

    def test_shared_karma(self):
        self.data.update(contracts=50, karma=1330, contractsloot=50000)
        result = exchange(self.data, self.bids, True)
        self.assertEqual(sorted(p["spend"] for p in result["picks"]), [50,700])
        self.data.update(access=[], focus="Trade Contracts")
        self.assertFalse(exchange(self.data, self.bids, True)["picks"])

    def test_missing_prices(self):
        self.data.update(shards=50, laurels=5, crests=50)
        self.assertEqual(exchange(self.data, {}, False)["total"], 0)
        self.assertEqual(len(exchange(self.data, self.bids, False)["picks"]), 1)

    def test_input_costs(self):
        self.data.update(shards=3, focus="Spirit Shards")
        self.bids.update(ask24294=10, ask24295=1000, ask24277=100)
        result = exchange(self.data, self.bids, False)
        self.assertEqual(result["cost"], 12000)
        self.assertEqual(result["total"], 3 * (21250 - 4000))

    def test_alternate_order(self):
        rows = [dict(key=k, price=1, qty=1, net=n, cost=c, fee=c) for k,n,c in
                [("a", 9, 4), ("b", 15, 10)]]
        picks, left = allocate(rows, dict(a=1,b=1), 10)
        self.assertEqual((left, picks[0]["net"]), (0,15))

    def test_page(self):
        client = create_app().test_client()
        self.assertEqual(client.get("/exchange", base_url="http://external.example").status_code,403)
        self.assertIn(b"Currency exchange", client.get("/exchange").data)
        headers = {"Origin":"http://localhost", "X-TEO":"wallet"}
        with patch.object(wallet,"prices",return_value=(self.bids,"now")):
            response = client.post("/wallet/plan", headers=headers, json=self.data)
            self.assertIn(b"COMBINED PLAN", response.data)
            self.data["lockprice"] = 0
            self.assertEqual(client.post("/wallet/plan", headers=headers, json=self.data).status_code,400)
