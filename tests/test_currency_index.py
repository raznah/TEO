import json
import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge import currency_index as index, wallet


class CurrencyIndexTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()
        self.headers = {"Origin": "http://localhost", "X-TEO": "wallet"}

    def test_bundled_ids(self):
        rows = index.normalize(index.INDEX["wallet"])
        self.assertGreaterEqual(len(rows), 80)
        self.assertTrue(all(r["icon"] for r in rows))
        self.assertTrue(set(wallet.FIELDS).issubset({r["id"] for r in rows}))
        self.assertEqual(len(set(index.ITEM_IDS)), 13)
        self.assertIn(87645, index.ITEM_IDS)

    @patch.object(wallet, "build_opener")
    def test_full_import(self, opener):
        request = opener.return_value.open
        request.return_value.__enter__.return_value.read.return_value = json.dumps([
            dict(id=1, value=10001), dict(id=999, value=77), dict(id=63, value=0)])
        data = {"key": "dummy-key-only", "catalogue": True}
        response = self.client.post("/wallet/import", headers=self.headers, json=data)
        self.assertEqual(response.json["amounts"], {"1": 10001, "999": 77, "63": 0})
        self.assertEqual(response.json["coin"], 10001)
        self.assertEqual(request.call_count, 1)
        self.assertNotIn(data["key"], response.text)

    @patch.object(wallet, "build_opener")
    def test_invalid_amounts(self, opener):
        for value in (True, -1, "123", 2**53):
            opener.return_value.open.return_value.__enter__.return_value.read.return_value = json.dumps([
                dict(id=1, value=5), dict(id=999, value=value)])
            with self.assertRaises(wallet.WalletError):
                wallet.read_wallet("dummy-key-only", catalogue=True)

    def test_metadata_safety(self):
        row = dict(id=300, icon="https://example.com/image.png", description="<b>Test</b>")
        result = index.normalize([row])[0]
        self.assertEqual(result["icon"], "")
        self.assertEqual(result["description"], "Test")
        with self.assertRaises(ValueError):
            index.normalize([row, row])

    @patch.object(index, "_until", 0)
    @patch.object(index, "_live", None)
    @patch.object(index, "urlopen")
    def test_public_cache(self, fetch):
        fetch.return_value.__enter__.return_value.read.return_value = json.dumps(index.INDEX["wallet"])
        for _ in range(2):
            response = self.client.get("/wallet/currencies")
            self.assertTrue(response.json["rows"])
            self.assertEqual(response.headers["Cache-Control"], "no-store")
        fetch.assert_called_once_with(wallet.BASE + "currencies?ids=all", timeout=5)

    @patch.object(index, "_until", 0)
    @patch.object(index, "_live", None)
    @patch.object(index, "urlopen", side_effect=TimeoutError)
    def test_offline(self, fetch):
        self.assertIsNone(self.client.get("/wallet/currencies").json["rows"])
        self.assertIn("Inscribed Shard", self.client.get("/wallet").text)
        self.assertNotIn('id="directory"', self.client.get("/exchange").text)
        self.assertIn('id="map-only"', self.client.get("/wallet/inventory").text)

    def test_season_choices(self):
        for path in ("/wallet", "/wallet/inventory"):
            page = self.client.get(path).text
            self.assertIn("map_seasons.js", page)
            for label in ("Season 3 (LW3)", "Season 4 (LW4)", "The Icebrood Saga (Season 5)"):
                self.assertIn(label, page)

    def test_season_four_ids(self):
        self.assertEqual({row["id"] for row in index.INDEX["items"] if row["season"] == "S4"},
                         {86069, 86977, 87645, 88955, 89537, 90783})

    def test_map_guides(self):
        items = index.INDEX["items"]
        self.assertEqual([item["id"] for item in items if item["season"] == "S4"],
                         [86069, 86977, 87645, 88955, 89537, 90783])
        for item in items:
            self.assertTrue(item["gather"] and item["spend"])
            if item["season"] == "S5":
                self.assertNotIn("yieldRange", item)
            else:
                low, high = item["yieldRange"]
                self.assertTrue(0 < low < high)
        self.assertEqual(items[6]["yieldRange"], [3, 5])

    def test_cached_map_totals_only(self):
        from teo import wallet_routes
        scan = dict(finder=[dict(id=87645, locations={"bank": 2, "char:Private": 3}),
                            dict(id=1, locations={"bank": 7})],
                    checked=123, oneTime=True, partial=True)
        with patch.dict(wallet_routes._reviews, {"sample": (["bank"], scan)}, clear=True):
            payload = dict(review="sample", sources=["bank"], mapOnly=True)
            response = self.client.post("/wallet/inventory/review", headers=self.headers, json=payload)
            self.assertEqual(response.json, dict(counts={"87645": 5}, partial=True,
                                                 checked=123, oneTime=True, characterCount=0))
            for change in (dict(review="expired"), dict(sources=[])):
                self.assertEqual(self.client.post("/wallet/inventory/review", headers=self.headers,
                                                  json={**payload, **change}).status_code, 410)

    @patch.object(wallet, "prices")
    def test_box_quotes_respect_access_and_missing_bids(self, prices):
        data = dict(coin=0, volatile=0, unbound=0, karma=0, gifts=0, agents=0, reserve=0)
        def compare():
            return self.client.post("/wallet/plan", headers=self.headers, json=data).text
        prices.return_value = (dict.fromkeys(wallet.ITEMS, 2000), "12:00 UTC")
        self.assertNotIn("data-box=", compare())
        data["access"] = ["PathOfFire", "S4"]
        self.assertIn('data-box="Volatile Magic" data-price="250"', compare())
        self.assertNotIn('data-box="Unbound Magic"', compare())
        prices.return_value = ({}, None)
        self.assertNotIn("data-box=", compare())

    def test_wallet_layout(self):
        page = self.client.get('/wallet').text
        self.assertIn('id="refresh-items" disabled', page)
        self.assertIn('<details class="other" open>', page)
        self.assertIn('Adjust balances', page)
        self.assertNotIn('id="load"', page)
        self.assertNotIn('id="refresh-items"', self.client.get('/exchange').text)

    @patch('teo.wallet_routes.inventory.rules', return_value={})
    @patch('teo.wallet_routes.wallet_key.read', return_value='saved')
    @patch('teo.wallet_routes.inventory.scan')
    def test_repeat_selected_scan(self, scan, key, rules):
        from teo import wallet_routes
        saved = dict(oneTime=False, characters=['Original'])
        scan.return_value = dict(characters=['Original'], finder=[])
        with patch.dict(wallet_routes._reviews, {'prior': (['bank'], saved)}, clear=True):
            result = self.client.post('/wallet/inventory', headers=self.headers,
                json=dict(action='refreshMap', review='prior', sources=['bank']))
            self.assertEqual(result.status_code, 200)
            scan.assert_called_once_with(['bank'], 'saved', ['Original'])
            self.assertEqual(list(result.json), ['review'])
            self.assertNotIn('prior', wallet_routes._reviews)
            self.assertIn(result.json['review'], wallet_routes._reviews)

    @patch('teo.wallet_routes.wallet_key.read')
    def test_reject_changed_or_temporary_sources(self, key):
        from teo import wallet_routes
        saved = dict(oneTime=False, characters=['A'])
        base = dict(action='refreshMap', review='prior', sources=['bank'])
        with patch.dict(wallet_routes._reviews, {'prior': (['bank'], saved)}, clear=True):
            for change in (dict(review='missing'), dict(sources=['bank','materials']),
                           dict(characters=['B']), dict(key='another')):
                self.assertIn(self.client.post('/wallet/inventory', headers=self.headers,
                              json={**base, **change}).status_code, (400, 409))
            saved['oneTime'] = True
            self.assertEqual(self.client.post('/wallet/inventory', headers=self.headers,
                             json=base).status_code, 409)
            key.assert_not_called()
