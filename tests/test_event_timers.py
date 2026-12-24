import base64
import unittest

from teo import create_app
from teo.knowledge.event_timers import TIMERS
from teo.reasoning.session_plan import EVENTS


class EventTimers(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(len({t['name'] for t in TIMERS}), 17)
        for timer in TIMERS:
            starts = timer['starts']
            self.assertTrue(starts)
            self.assertEqual(starts, sorted(set(starts)))
            self.assertTrue(all(0 <= m < 1440 for m in starts))
            name, code = timer['point']
            self.assertTrue(name)
            self.assertRegex(code, r'^\[&[A-Za-z0-9+/]{7}=\]$')
            self.assertEqual(base64.b64decode(code[2:-1])[0], 4)

    def test_shared_schedule(self):
        for key, label in [('boss','Shadow Behemoth'), ('gerent','Chak Gerent'), ('tarir','Octovine')]:
            timer = next(t for t in TIMERS if label in t['name'])
            self.assertEqual(timer['starts'], list(range(EVENTS[key], 1440, 120)))

    def test_navigation_and_copy(self):
        client = create_app().test_client()
        html = client.get('/events').get_data(as_text=True)
        self.assertIn('href="/events" aria-current="page"', html)
        self.assertEqual(html.count('class="wp-copy"'), len(TIMERS))
        self.assertIn('Ley-Line Confluence WP · Copy', html)
        self.assertIn('href="/activities"', client.get('/planner').get_data(as_text=True))
        self.assertEqual(client.get('/activities').status_code, 200)
