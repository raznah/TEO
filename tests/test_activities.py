import os
import tempfile
import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge import activity_catalogue as data
from teo.reasoning.activities import catalogue


class ActivityTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, LOCALAPPDATA=folder.name)
        env.start()
        self.addCleanup(env.stop)
        self.client = create_app().test_client()
        self.headers = {'Origin': 'http://localhost', 'X-TEO': 'wallet'}

    def save(self, values):
        return self.client.post('/preferences', json=values, headers=self.headers)

    def test_solo_access(self):
        values = {'fish': 'Enjoy', 'explore': 'Enjoy', 'play': 'Solo', 'raids': 'Exclude'}
        for access, first in [([], 'explore'), (['EndOfDragons'], 'fish')]:
            cards = catalogue(values, access, None)
            self.assertEqual(cards[0]['key'], first)
            self.assertTrue(all(c['blocked'] or c['party'] == 'Solo' for c in cards))
            self.assertIn('Excluded', next(c['blocked'] for c in cards if c['key'] == 'raids'))

    def test_neutral(self):
        self.assertEqual(len(data.IDS), 19)
        self.assertFalse(any(c['score'] for c in catalogue({}, [], None)))
        page = self.client.post('/activities', json=[], headers=self.headers)
        self.assertIn(b'Browse all activities', page.data)

    def test_old_preferences_link_opens_settings(self):
        response = self.client.get('/preferences')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, '/settings#play')

    def test_unified_settings_panels(self):
        html = self.client.get('/settings').get_data(as_text=True)
        for panel in ['account', 'content-access', 'play', 'interests-list',
                      'equipment', 'defaults', 'sources']:
            self.assertEqual(html.count('<details id="' + panel + '"'), 1)
        self.assertEqual(html.count('class="source"'), 2)
        self.assertIn('href="/wallet/inventory"', html)

    def test_persistence_and_reset(self):
        self.assertEqual(self.save({'fish': 'Enjoy', 'key': 'discard'}).status_code, 200)
        page = create_app().test_client().get('/settings', base_url='http://localhost:6701')
        self.assertIn(b'option selected>Enjoy', page.data)
        self.assertEqual(data.read(), {'fish': 'Enjoy'})
        self.assertEqual(self.save({}).status_code, 200)
        self.assertEqual(data.read(), {})

    def test_all_excluded(self):
        self.save(dict.fromkeys(data.IDS, 'Exclude'))
        page = self.client.post('/activities', json=[], headers=self.headers)
        self.assertIn(b'No matching picks', page.data)
        self.assertNotIn(b'Top pick', page.data)

    def test_invalid_input_and_origin(self):
        self.assertEqual(self.save({'fish': 1}).status_code, 400)
        self.assertEqual(self.client.post('/preferences', json={}).status_code, 403)
        self.assertFalse(data.location().exists())

    def test_style(self):
        cards = catalogue({'difficulty': 'Easy', 'pace': 'Relaxed', 'play': 'Group'}, [], None)
        self.assertEqual(cards[0]['score'], 3)
        self.assertTrue(all(c['blocked'] or c['party'] != 'Solo' for c in cards))

    def test_shared_menu(self):
        for path in ['/', '/wallet', '/exchange', '/wallet/inventory', '/fishing', '/settings', '/activities', '/planner']:
            html = self.client.get(path).get_data(as_text=True)
            menu = html.split('<nav class="teo-menu"')[1].split('</nav>')[0]
            self.assertIn('href="' + path + '" aria-current="page"', menu)
            labels = ['Dashboard', 'Fishing', 'Wallet', 'Exchange', 'Activities', 'Planner', 'Inventory', 'Advanced Settings']
            self.assertNotIn('href="/preferences"', menu)
            self.assertEqual(menu.count('aria-current="page"'), 1)
            order = [menu.index('>' + label + '<') for label in labels]
            self.assertEqual(order, sorted(order))

    def test_solo_easy_with_festival(self):
        festival = {'name': 'Wintersday', 'location': "Divinity's Reach"}
        prefs = {'play': 'Solo', 'difficulty': 'Easy', 'roam': 'Enjoy'}
        cards = catalogue(prefs, ['EndOfDragons'], festival)
        self.assertEqual([c['key'] for c in cards if not c['blocked']],
                         ['fish', 'gather', 'explore', 'achieve', 'festival', 'craft'])
        self.assertIn('exceeds', next(c['blocked'] for c in cards if c['key'] == 'roam'))

    def test_difficulty_limits(self):
        for level, allowed in [('Easy', {'Easy'}), ('Medium', {'Easy', 'Medium'}),
                               ('Hard', {'Easy', 'Medium', 'Hard'})]:
            cards = catalogue({'difficulty': level}, [], None)
            self.assertEqual({c['level'] for c in cards if not c['blocked']}, allowed)

    def test_interests_win_over_pace(self):
        prefs = {'play': 'Solo', 'pace': 'Relaxed', 'jump': 'Enjoy', 'fish': 'Exclude'}
        cards = catalogue(prefs, ['EndOfDragons'], None)
        self.assertEqual(cards[0]['key'], 'jump')
        self.assertIn('You enjoy', cards[0]['why'])

    def test_only_one_choice(self):
        self.save({key: 'Exclude' for key in data.IDS if key != 'explore'})
        html = self.client.post('/activities', json=[], headers=self.headers).get_data(as_text=True)
        self.assertEqual(html.count('data-pick'), 1)
        self.assertNotIn('id="another"', html)
        self.assertIn('<details class="other"><summary>', html)


class PublicEventsTests(unittest.TestCase):
    def routes(self, difficulty='Easy', access=(), **override):
        from teo.reasoning.farm_plan import options
        prefs = dict(play='Solo + public events', difficulty=difficulty)
        prefs.update(override)
        return {c['key']: c for c in options(prefs, access, None) if not c['blocked']}

    def test_easy_includes_solo_and_public(self):
        rows = self.routes()
        self.assertTrue({'boss', 'farm', 'riba', 'gather'} <= rows.keys())
        self.assertFalse({'meta', 'dragon', 'drizzle'} & rows.keys())
        self.assertIn('Join solo', rows['boss']['why'])

    def test_strict_solo_stays_strict(self):
        self.assertFalse({'boss','farm','riba'} & self.routes(play='Solo').keys())

    def test_access_and_organized_groups(self):
        self.assertNotIn('dragon', self.routes('Medium', ['PathOfFire']))
        rows = self.routes('Hard', ['S4','S5','PathOfFire','EndOfDragons','HeartOfThorns'])
        self.assertTrue({'meta','dragon','drizzle'} <= rows.keys())
        self.assertFalse({'zen','raids','fractals','dungeons','strikes','guild','pvp','wvw'} & rows.keys())

    def test_parent_exclusions_apply(self):
        rows = self.routes('Medium', ['S4','S5','PathOfFire'], farm='Exclude', meta='Exclude')
        self.assertFalse({'farm','riba','meta','dragon','drizzle'} & rows.keys())

    def test_setting_round_trip(self):
        prefs = dict(play='Solo + public events', difficulty='Easy')
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, LOCALAPPDATA=folder):
            client = create_app().test_client()
            headers = {'Origin':'http://localhost', 'X-TEO':'wallet'}
            self.assertEqual(client.post('/preferences',json=prefs,headers=headers).status_code,200)
            self.assertEqual(data.read(), prefs)
            self.assertIn(b'Join solo', client.post('/activities',json=[],headers=headers).data)
