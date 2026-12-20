import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from teo import create_app
from teo.knowledge import daily_rotation as rotation
from teo.knowledge.fish_species import get_fish_species
from teo.knowledge.fishing_pools import get_fishing_pools
from teo.reasoning.fishing import get_fishing_recommendations


class RotationTests(unittest.TestCase):
    def test_catalog(self):
        pools = {p["pool_id"] for p in get_fishing_pools()}
        for fish in get_fish_species():
            self.assertTrue(fish["fishing_hole_ids"])
            self.assertTrue(set(fish["fishing_hole_ids"]) <= pools)
            self.assertEqual(fish["daily_catch_eligible"], bool(fish["exchange_routes"]))

    def test_invalid_snapshots(self):
        routes = {"janthir_syntri": {"required_fish_id": "flowerhead"}}
        for date in ("", "2000-01-01", "2999-12-31", None):
            with patch.object(rotation, "load_daily_rotation", return_value=dict(date=date, routes=routes)):
                self.assertEqual(get_fishing_recommendations(), [])
        for error in (FileNotFoundError(), ValueError()):
            with patch.object(rotation, "load_daily_rotation", side_effect=error):
                self.assertIsNone(rotation.get_daily_rotation())

    def test_invalid_targets(self):
        for key in ("mouse_eared_octopus", "violet_screamer", "unknown", [], None):
            data = {"date": rotation.utc_today(), "routes": {"janthir_syntri": {"required_fish_id": key}}}
            with patch.object(rotation, "load_daily_rotation", return_value=data):
                self.assertEqual(get_fishing_recommendations(), [])

    def test_shared_limit_and_dashboard(self):
        routes = {"lowland_shore": {"required_fish_id": "violet_screamer"},
                  "janthir_syntri": {"required_fish_id": "indigo_drakefish"},
                  "mistburned_barrens": {"required_fish_id": "angler_eel"}}
        with patch.object(rotation, "load_daily_rotation", return_value=dict(date=rotation.utc_today(), routes=routes)):
            items = get_fishing_recommendations()
            self.assertEqual([r["amount"] for r in items], [2, 1])
            page = create_app().test_client().get("/")
            self.assertIn(b'/fishing?fish=indigo_drakefish', page.data)

    def test_snapshot_replacement(self):
        with TemporaryDirectory() as folder, patch.object(rotation, "RESOURCES", Path(folder)):
            path = Path(folder) / "daily_rotation.json"
            for arg in ("janthir_syntri=flowerhead", "--clear"):
                with patch("sys.argv", ["rotation", arg]):
                    rotation.main()
                data = json.loads(path.read_text())
                self.assertEqual(bool(data["date"]), arg != "--clear")
                self.assertEqual(data["routes"]["janthir_syntri"]["required_fish_id"],
                                 "" if arg == "--clear" else "flowerhead")
