from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge import inventory, wallet

KEY = "test-inventory-only"


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()
        self.store = self.enterContext(patch("teo.wallet_routes.wallet_key"))
        self.store.read.return_value = KEY
        self.api = self.enterContext(patch.object(inventory, "get"))
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(inventory, "RULES", self.folder / "rules.json"))
        self.api.side_effect = self.fake

    def fake(self, path, key=None):
        if path.startswith("account/"):
            self.assertEqual(key, KEY)
            return [None, dict(id=5, count=10), dict(id=5, count=1),
                    dict(id=6, count=10, binding="Account"), dict(id=5, count=90, binding="Character")]
        self.assertIsNone(key)
        if path.startswith("items?"):
            return [dict(id=5, name="Test ore", flags=[])]
        self.assertTrue(path.startswith("commerce/listings?"))
        return [dict(id=5, buys=[dict(unit_price=500, quantity=3), dict(unit_price=200, quantity=12)])]

    def post(self, url="inventory", **data):
        return self.client.post("/wallet/" + url, json=data,
                                headers={"Origin": "http://localhost", "X-TEO": "wallet"})

    def test_idle(self):
        self.assertEqual(self.client.get("/wallet/inventory").status_code, 200)
        for sources in ([], ["bank", "bank"], ["other"], "bank", [None]):
            self.assertEqual(self.post(action="scan", sources=sources).status_code, 400)
        self.store.read.assert_not_called()
        self.api.assert_not_called()

    def test_sources(self):
        for sources in (["bank"], ["materials"], ["bank", "materials"]):
            self.api.reset_mock()
            response = self.post(action="scan", sources=sources)
            self.assertNotIn(KEY.encode(), response.data)
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            # Parallel workers may request either storage source first.
            calls = [c.args[0] for c in self.api.call_args_list if c.args[0].startswith("account/")]
            self.assertCountEqual(calls, ["account/" + s for s in sources])
            self.assertEqual(len(response.json["rows"]), 1)
            row = response.json["rows"][0]
            self.assertEqual(row["bank"] + row["materials"], 11 * len(sources))
            self.assertEqual(row["bids"][0], [500, 3])

    def test_partial(self):
        def partial(path, key=None):
            if path == "account/bank":
                raise wallet.WalletError("No access")
            return self.fake(path, key)
        self.api.side_effect = partial
        result = self.post(action="scan", sources=["bank","materials"]).json
        self.assertTrue(result["warnings"])
        self.assertEqual(result["rows"][0]["bank"], 0)

    def test_one_time(self):
        self.assertEqual(self.post(action="scan", sources=["materials"], key=KEY).status_code, 200)
        self.assertFalse(self.store.mock_calls)

    def test_permission_required_before_replacing(self):
        self.api.side_effect = None
        with patch.object(wallet, "read_wallet", return_value={"coin": 1}):
            self.api.return_value = dict(permissions=["account","wallet"])
            self.assertEqual(self.post("connect", key=KEY).status_code, 400)
            self.store.save.assert_not_called()
            self.api.return_value = dict(permissions=["account","wallet","inventories"])
            self.assertEqual(self.post("connect", key=KEY).status_code, 200)
            self.store.save.assert_called_once_with(KEY)
            self.assertEqual([c.args[0] for c in self.api.call_args_list], ["tokeninfo"] * 2)

    def test_rules(self):
        for value in (True, -1, "invalid", 1.5):
            self.assertEqual(self.post(action="protect", id=5, value=value).status_code, 400)
        for value in (10000, "all", 0):
            self.assertEqual(self.post(action="protect", id=5, value=value).status_code, 200)
            self.assertEqual(inventory.rules(), {"5":value} if value else {})
        self.api.assert_not_called()

    def test_bad_rules(self):
        inventory.RULES.write_text("invalid")
        self.assertEqual(self.post(action="scan", sources=["bank"]).status_code, 400)

    def test_no_origin(self):
        self.assertEqual(self.client.post("/wallet/inventory", json={"action":"scan","sources":["bank"]}).status_code,403)
        self.api.assert_not_called()

    def test_names_survive_market_failure(self):
        def fake(path, key=None):
            if path.startswith("items?"):
                return [dict(id=12142, name="Onion", flags=[])]
            raise wallet.WalletError("Market offline")
        self.api.side_effect = fake
        self.assertEqual(inventory.batch({12142:9})[12142], ("Onion", [], "Price unavailable"))

    def test_bound_and_unknown_flags_keep_names_without_sales(self):
        self.api.side_effect = None
        self.api.return_value = [dict(id=1, name="Bound example", flags=["AccountBound"]),
                                 dict(id=2, name="Unverified example")]
        result = inventory.batch({1:10, 2:5})
        self.assertEqual(result[1], ("Bound example", [], "Bound item"))
        self.assertEqual(result[2], ("Unverified example", [], "Trade status unavailable"))
        self.assertEqual(self.api.call_count, 1)

    def test_partial_lookup_and_malformed_order(self):
        self.api.side_effect = None
        self.api.side_effect = [
            [dict(id=12142, name="Onion", flags=[])],
            [dict(id=12132, name="Loaf of Bread", flags=[])],
            [dict(id=12142, buys=[None, dict(unit_price=10, quantity=3)]),
             dict(id=12132, buys=[])]]
        result = inventory.batch({12142:9, 12132:1})
        self.assertEqual(result[12142], ("Onion", [[10,3]], ""))
        self.assertEqual(result[12132], ("Loaf of Bread", [], "No buy orders"))

    def test_cached_name_is_never_a_price(self):
        with patch.object(inventory, "_names", {5:"Test ore"}):
            self.api.side_effect = wallet.WalletError("Unavailable")
            self.assertEqual(inventory.batch({5:20})[5], ("Test ore", [], "Item data unavailable"))

    def test_restore_review_without_api_or_saved_key(self):
        for sources in (['bank'], ['materials'], ['bank', 'materials']):
            scan = self.post(action='scan', sources=sources, key=KEY).json
            calls = self.api.call_count
            restored = self.post('inventory/review', review=scan['review'], sources=sources)
            self.assertEqual(restored.json['rows'], scan['rows'])
            self.assertEqual(restored.json['checked'], scan['checked'])
            self.assertTrue(restored.json['oneTime'])
            self.assertNotIn(KEY.encode(), restored.data)
            self.assertEqual(self.api.call_count, calls)
        self.store.read.assert_not_called()

    def test_restore_uses_latest_protection(self):
        token = self.post(action='scan', sources=['bank']).json['review']
        self.post(action='protect', id=5, value='all')
        page = self.post('inventory/review', review=token, sources=['bank'])
        self.assertEqual(page.json['rules'], {'5':'all'})

    def test_review_clear_and_source_isolation(self):
        token = self.post(action='scan', sources=['bank']).json['review']
        self.assertEqual(self.post('inventory/review', review=token, sources=['materials']).status_code, 410)
        self.assertTrue(self.post('inventory/review', review=token, discard=True).json['cleared'])
        self.assertEqual(self.post('inventory/review', review=token, sources=['bank']).status_code, 410)

    def test_account_changes_invalidate_reviews(self):
        with patch.object(wallet, 'read_wallet', return_value={}), patch.object(inventory, 'verify_permissions'):
            for action in ('connect', 'import', 'forget'):
                token = self.post(action='scan', sources=['bank']).json['review']
                self.assertEqual(self.post(action, key=KEY).status_code, 200)
                self.assertEqual(self.post('inventory/review', review=token, sources=['bank']).status_code, 410)

    def test_key_change_during_scan(self):
        def changed(*args):
            self.post('forget')
            return dict(rows=[], warnings=[])
        with patch.object(inventory, 'scan', side_effect=changed):
            self.assertEqual(self.post(action='scan', sources=['bank']).status_code, 409)

    def character_api(self, path, key=None):
        if path == 'characters':
            return ['Bard', 'Test Hero']
        if path == 'characters/Test%20Hero/inventory':
            return {'bags':[None, {'inventory':[None, dict(id=5,count=3),
                        dict(id=5,count=7,binding='Character'), dict(id=9,count=1)]}]}
        if path.startswith('items?'):
            return [dict(id=5,name='Ore',flags=[],icon='https://render.guildwars2.com/file/A/5.png'),
                    dict(id=6,name='Book',flags=[]),dict(id=9,name='Ring',flags=['AccountBound'])]
        return self.fake(path, key)

    def test_roster_reads_names_only(self):
        self.api.side_effect = self.character_api
        self.assertEqual(self.post(action='roster').json['characters'], ['Bard','Test Hero'])
        self.api.assert_called_once_with('characters', KEY)

    def test_storage_never_loads_characters(self):
        self.post(action='scan', sources=['bank','materials'])
        self.assertFalse(any(c.args[0].startswith('characters') for c in self.api.call_args_list))

    def test_bag_opt_in_and_bound_stacks(self):
        self.api.side_effect = self.character_api
        result = self.post(action='scan',sources=[],characters=['Test Hero'],key=KEY).json
        self.store.read.assert_not_called()
        self.assertEqual(result['finder'][0]['locations'], {'char:Test Hero':10})
        self.assertEqual(result['finder'][0]['bound'], 7)
        self.assertTrue(result['finder'][0]['icon'].endswith('/5.png'))
        self.assertEqual(result['finder'][1]['bound'], 1)
        self.assertEqual([r['id'] for r in result['rows']], [5])
        self.assertEqual(result['rows'][0]['locations'], {'char:Test Hero':3})
        self.assertFalse(any('Bard' in c.args[0] for c in self.api.call_args_list))

    def test_combined_locations_and_restoration(self):
        self.api.side_effect = self.character_api
        sources = ['bank','materials']
        page = self.post(action='scan', sources=sources, characters=['Test Hero'])
        self.assertNotIn(KEY.encode(),page.data)
        self.assertEqual(sum(page.json['rows'][0]['locations'].values()),25)
        self.assertEqual(sum(page.json['finder'][0]['locations'].values()),212)
        n = self.api.call_count
        restored = self.post('inventory/review',sources=sources,review=page.json['review']).json
        self.assertEqual(restored['finder'],page.json['finder'])
        self.assertEqual(restored['characters'],['Test Hero'])
        self.assertEqual(self.api.call_count,n)

    def test_invalid_or_unknown_character(self):
        self.api.side_effect = self.character_api
        for names in ('Test Hero', ['Bard','Bard'], [None], ['../bank'], ['Unknown']):
            self.assertEqual(self.post(action='scan',sources=[],characters=names).status_code,400)
        self.assertFalse(any('/inventory' in c.args[0] for c in self.api.call_args_list))

    def test_partial_bag_scan(self):
        def partial(path,key=None):
            if path == 'characters/Bard/inventory':
                raise wallet.WalletError('Unavailable')
            return self.character_api(path,key)
        self.api.side_effect = partial
        review = self.post(action='scan',sources=[],characters=['Bard','Test Hero']).json
        self.assertIn('Bard',review['warnings'][0])
        self.assertEqual(review['characters'],['Bard','Test Hero'])
        self.assertEqual(review['finder'][0]['locations'], {'char:Test Hero':10})

    def test_missing_characters_access(self):
        self.api.side_effect = wallet.WalletError('Denied')
        response = self.post(action='roster')
        self.assertEqual(response.status_code,400)
        self.assertIn('Characters',response.json['error'])
