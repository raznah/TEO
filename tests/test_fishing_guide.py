import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge.fish_species import get_fish_species


class FishingGuideTests(unittest.TestCase):
    def setUp(self):
        app = create_app()
        app.testing = True
        self.client = app.test_client()

    def test_dashboard_links_to_guide(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/fishing"', response.data)

    def test_species_and_details(self):
        response = self.client.get("/fishing")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        for fish in get_fish_species():
            self.assertEqual(html.count(f'data-id="{fish["fish_id"]}"'), 1)
            self.assertEqual(html.count(f'id="fish-{fish["fish_id"]}"'), 1)

    @patch("teo.routes.get_fish_species", return_value=[])
    def test_empty_guide(self, loader):
        self.assertIn(b"No species available", self.client.get("/fishing").data)
