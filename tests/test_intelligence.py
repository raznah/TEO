import json
import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge import market
from teo.knowledge.fish_species import get_fish_species, waypoints
from teo.reasoning.fishing import exchanges
from teo.reasoning.scout import daily_panel


class IntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("teo.reasoning.fishing.get_daily_rotation", return_value=None))
        self.enterContext(patch.object(market, "_until", 0))
        self.enterContext(patch.object(market, "_cached", {}))

    def test_map_starts_and_vendor_links(self):
        points = waypoints()
        for fish in get_fish_species():
            self.assertIn(fish["map_ids"][0], points["starts"])
            for route in fish["exchange_routes"]:
                self.assertIn(route, points["vendors"])

    def test_new_species_and_guide(self):
        page = create_app().test_client().get("/fishing").get_data(as_text=True)
        for key in ["spectral_jellyfish", "white_bass", "sockeye", "rainbow_trout"]:
            self.assertIn(f'id="fish-{key}"', page)
        self.assertIn('data-cycle="cantha"', page)

    def test_shared_fillets(self):
        row = dict(name="White Bass", rarity="Masterwork")
        reports = dict.fromkeys(["janthir_syntri", "lowland_shore", "mistburned_barrens"], row)
        panel = daily_panel(dict(reports=reports, checked="", state="current"))
        self.assertEqual((panel["fillets"], panel["total"]), (2, 0))
        self.assertEqual(len(exchanges(reports)), 3)

    def test_unknown_fish_links_to_wiki(self):
        row = dict(name="Unknown & Fish", rarity="Rare")
        feed = dict(reports={"arborstone": row}, checked="", state="current")
        with patch("teo.knowledge.wiki_catches.get_reports", return_value=feed):
            data = create_app().test_client().get("/daily-catch").data
        self.assertIn(b"Special:Search?search=Unknown%20%26%20Fish", data)

    @patch.object(market, "urlopen")
    def test_bid_only_and_cache(self, request):
        rows = [{"id": 96347, "buys": {"quantity": 4, "unit_price": 12345},
                 "sells": {"unit_price": 15000}},
                {"id": 95673, "buys": {"quantity": 0, "unit_price": 450}}]
        request.return_value.__enter__.return_value.read.return_value = json.dumps(rows).encode()
        client = create_app().test_client()
        self.assertEqual(client.get("/market/fishing").json["bids"], {"ambergris": 12345})
        client.get("/market/fishing")
        request.assert_called_once()

    @patch.object(market, "urlopen", side_effect=TimeoutError)
    def test_offline(self, request):
        self.assertEqual(create_app().test_client().get("/market/fishing").json["bids"], {})
