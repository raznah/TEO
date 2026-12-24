import base64
import unittest

from teo import create_app
from teo.knowledge.event_timers import TIMERS
from teo.reasoning.session_plan import EVENTS


class EventTimers(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(len({t['name'] for t in TIMERS}), 35)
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

    def test_content_and_waypoints(self):
        from teo.knowledge.event_preferences import CONTENT
        self.assertEqual({row['content'] for row in TIMERS}, set(CONTENT))
        self.assertEqual({t['name'] for t in TIMERS if t['content']=='S4'},
                         {'The Oil Floes', 'Death-Branded Shatterer'})
        self.assertEqual(len(next(t for t in TIMERS if t['name']=='Junundu Rising')['starts']), 24)

    def test_restart_and_isolation(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from teo.knowledge.event_preferences import preferences
        with TemporaryDirectory() as folder, patch('teo.knowledge.activity_catalogue.location',
                                                   return_value=Path(folder)/'preferences.json'):
            client = create_app().test_client()
            data = dict(scope='S4', only=True, favorites=['The Oil Floes'], access=['S4'], kind='Meta event')
            headers = {'Origin':'http://localhost', 'X-TEO':'wallet'}
            self.assertEqual(client.post('/events/preferences', json=data).status_code, 403)
            self.assertEqual(client.post('/events/preferences', json=data, headers=headers).status_code, 200)
            self.assertEqual(preferences(), data)
            self.assertIn(b'"scope": "S4"', create_app().test_client().get('/events').data)
            for bad in [dict(only=1), dict(scope='S9'), dict(favorites=[{}]), dict(access=['wrong']), dict(key='fake')]:
                self.assertEqual(client.post('/events/preferences', json=bad, headers=headers).status_code, 400)
            self.assertEqual(preferences(), data)
            self.assertFalse((Path(folder)/'preferences.json').exists())
