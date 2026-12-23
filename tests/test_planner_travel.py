import base64
import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge.activity_catalogue import IDS
from teo.knowledge.farm_routes import KEYS
from teo.knowledge.planner_travel import FESTIVALS, ROUTES, STOPS, travel
from teo.reasoning.exchange import STARTS


class TravelTests(unittest.TestCase):
    def test_all_routes_have_directions(self):
        self.assertEqual(set(ROUTES), IDS | KEYS)
        for key in ROUTES:
            stops, hint = travel(key)
            self.assertTrue(hint)
            if not stops:
                self.assertIn(key, ('wvw','roam','guild','achieve','pvp','ranked','festival'))

    def test_map_link_format(self):
        ids = {}
        for name, code in [*STOPS.values(), *STARTS.values()]:
            self.assertRegex(code, r'^\[&[A-Za-z0-9+/]{7}=\]$')
            raw = base64.b64decode(code[2:-1], validate=True)
            self.assertEqual((len(raw), raw[0]), (5, 4))
            number = int.from_bytes(raw[1:], 'little')
            self.assertGreater(number, 0)
            self.assertEqual(ids.setdefault(number, name), name)
        self.assertEqual(ids[2903], 'Allied Encampment')

    def test_multiple_stops_and_alternatives(self):
        self.assertEqual([x[0] for x in travel('peaks')[0]],
                         ["History's End", 'Observation Deck', 'Moorage'])
        self.assertEqual(len(travel('tarir')[0]), 4)
        self.assertEqual(len(travel('raids')[0]), 2)

    def test_seasonal_starts(self):
        for event in FESTIVALS:
            self.assertTrue(travel('festival', {'id':event})[0])
        self.assertFalse(travel('festival', {'id':'unknown'})[0])

    def plan(self, **choices):
        with patch('teo.session_routes.read', return_value={}), \
             patch('teo.session_routes.get_current_festival', return_value=None), \
             patch('teo.session_routes.exchange_prices', return_value=({'1':1}, 'test')), \
             patch('teo.session_routes.farms.quotes', return_value={96347:(10000, 3, 'test')}):
            response = create_app().test_client().post('/planner', json=dict(
                minutes=60, goal='Profit', skip=[], **choices),
                headers={'Origin':'http://localhost','X-TEO':'wallet'})
            self.assertEqual(response.status_code, 200)
            return response.get_data(as_text=True)

    def test_kourna_button_and_total(self):
        html = self.plan(ready=['kourna'], access=['PathOfFire','S4','EndOfDragons'])
        self.assertIn('data-waypoint="[&amp;BFcLAAA=]"', html)
        self.assertIn('Allied Encampment Waypoint', html)
        self.assertIn('2g 55s 00c', html)

    def test_missing_access_hides_kourna(self):
        self.assertNotIn('Allied Encampment Waypoint', self.plan(ready=['kourna'],access=[]))
