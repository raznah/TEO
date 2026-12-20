import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from teo import create_app
from teo.knowledge import wiki_catches as wiki
from teo.reasoning.scout import daily_panel


def table(zone, fish, grade, date="December 20, 2026"):
    return f"""<h4><a>{zone}</a> Fishmonger</h4>
    <table><tr><th>Date (UTC)</th><th>Fish</th></tr>
    <tr><td>{date}</td><td><a><img></a><a>{fish}</a></td>
    <td><span>{grade[0]}</span>{grade[1:]}</td>
    <td>Example region</td><td>Fishing Hole: Lake Fish</td>
    <td>Favored Bait: Any</td><td>Time of Day: Any</td></tr></table>"""


PAGE = (table("Arborstone", "Spectral Jellyfish", "ERare")
        + table("Lowland Shore", "White Bass", "DMasterwork")
        + table("Janthir Syntri", "Rainbow Trout", "ERare")
        + table("Mistburned Barrens", "Sockeye", "ERare"))


class WikiTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = datetime(2026, 12, 20, 23, 58, tzinfo=timezone.utc)
        self.cache = Path(folder.name) / "cache.json"
        self.enterContext(patch.object(wiki, "CACHE", self.cache))
        self.clock = self.enterContext(patch.object(wiki, "datetime", wraps=datetime))
        self.clock.now.return_value = self.now
        self.fetch = self.enterContext(patch.object(wiki, "download", return_value=PAGE))
        self.manual = self.enterContext(patch("teo.reasoning.fishing.get_daily_rotation", return_value=None))

    def test_four_tables_three_trades(self):
        panel = daily_panel(wiki.get_reports())
        self.assertEqual(len(panel["offers"]), 4)
        self.assertEqual(len(panel["picks"]), 3)
        self.assertEqual(panel["total"], 3)
        self.assertEqual(panel["offers"][-1]["reward"], "1 Flawless Fish Fillet")

    def test_cache_and_midnight(self):
        wiki.get_reports()
        self.assertEqual(len(wiki.get_reports()["reports"]), 4)
        self.fetch.assert_called_once()
        self.clock.now.return_value += timedelta(minutes=2)
        self.assertEqual(wiki.get_reports()["state"], "waiting")
        self.assertEqual(self.fetch.call_count, 2)

    def test_invalid_cache_and_markup(self):
        self.cache.write_text("{", encoding="utf-8")
        self.fetch.return_value = "<html>Unavailable</html>"
        self.assertEqual(wiki.get_reports()["state"], "unrecognized")

    def test_future_and_archive(self):
        self.fetch.return_value = table("Arborstone", "Sockeye", "ERare", "December 21, 2026")
        self.fetch.return_value += "<tr><td>December 20, 2026</td></tr>"
        self.assertFalse(wiki.get_reports()["reports"])

    def test_manual_wins_per_route(self):
        self.manual.return_value = {"routes": {"janthir_syntri": {"required_fish_id": "indigo_drakefish"}}}
        panel = daily_panel(wiki.get_reports())
        self.assertEqual(panel["total"], 4)
        self.assertEqual(panel["picks"][0]["reason"], "Manual")
        self.assertEqual(len(panel["offers"]), 4)

    def test_offline_panel(self):
        self.fetch.side_effect = TimeoutError()
        self.manual.return_value = {"routes": {"janthir_syntri": {"required_fish_id": "flowerhead"}}}
        page = create_app().test_client().get("/daily-catch")
        self.assertIn(b"Wiki unavailable", page.data)
        self.assertIn(b"fish=flowerhead", page.data)

    def test_partial_and_escaped(self):
        self.fetch.return_value = table("Arborstone", "&lt;test&gt;", "ERare")
        page = create_app().test_client().get("/daily-catch")
        self.assertIn(b"1 of 4", page.data)
        self.assertIn(b"&lt;test&gt;", page.data)
