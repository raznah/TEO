import unittest
from unittest.mock import patch
from teo import create_app
from teo.knowledge.session_inputs import reward
from teo.reasoning.session_plan import choose


def block(key, duration, extra=5, net=None, score=0):
    return dict(key=key, total=duration+extra, extra=extra, net=net, score=score)


class PlannerTests(unittest.TestCase):
    def setUp(self):
        bids = patch('teo.session_routes.farms.quotes', return_value={})
        bids.start()
        self.addCleanup(bids.stop)
        event = patch('teo.session_routes.get_current_festival', return_value=None)
        event.start()
        self.addCleanup(event.stop)

    def test_travel(self):
        rows = [block('travel', 40, 10)]
        self.assertFalse(choose(rows, 45, 0, 'Fun', '')[0])
        self.assertTrue(choose(rows, 50, 0, 'Fun', '')[0])

    def test_profit_combination(self):
        rows = [block('large', 55, net=500), block('a', 25, net=300), block('b', 25, net=301)]
        plan, _ = choose(rows, 60, 0, 'Profit', '')
        self.assertEqual([r['key'] for r in plan], ['b', 'a'])

    def test_goals(self):
        for goal, first in [('Fun', 'fish'), ('Profit', 'farm'), ('Progression', 'fish')]:
            rows = [block('fish', 20, net=100, score=5), block('farm', 20, net=800)]
            self.assertEqual(choose(rows, 30, 0, goal, 'fish')[0][0]['key'], first)

    def test_boss_window(self):
        rows = [block('boss', 20, net=500), block('a', 25, net=200), block('b', 25, net=100)]
        plan, _ = choose(rows, 90, 68, 'Profit', '')
        self.assertEqual([r['key'] for r in plan], ['a','boss','b'])
        self.assertEqual(plan[1]['wait'], 2)
        self.assertFalse(choose(rows[:1], 60, 101, 'Fun', '')[0])

    def test_fees_and_depth(self):
        self.assertEqual(reward('gather', None, 10, 10, (100,10,'t'))[0], 840)
        self.assertIsNone(reward('gather', None, 10, 10, (100,9,'t'))[0])
        self.assertEqual(reward('dungeons', None, 100, 0, None)[0], 6200)
        self.assertEqual(reward('dungeons', 100, 0, 0, None)[0], 85)

    def test_unpriced(self):
        self.assertTrue(choose([block('a',10)],30,0,'Profit','')[1])
        self.assertFalse(choose([block('a',10,net=-1)],30,0,'Profit','')[0])

    def test_limits(self):
        for budget in (30, 45, 60, 120):
            for goal in ('Profit', 'Balanced', 'Fun', 'Progression', 'Surprise me'):
                rows = [block(str(k), k, net=k) for k in (10,15,20,25,30,45,60)]
                plan, _ = choose(rows, budget, 0, goal, '10')
                self.assertLessEqual(sum(s['total'] for s in plan), budget)
                self.assertEqual(len(plan), len({s['key'] for s in plan}))

    def test_manual_completion(self):
        client = create_app().test_client()
        headers = {'Origin':'http://localhost', 'X-TEO':'wallet'}
        data = dict(minutes=60, goal='Profit', access=[], ready=['dungeons'], skip=[])
        with patch('teo.session_routes.read', return_value={}):
            self.assertEqual(client.get('/planner').status_code, 200)
            self.assertEqual(client.post('/planner', json=data).status_code, 403)
            def post():
                return client.post('/planner', json=data, headers=headers)
            self.assertIn(b'data-replace="dungeons"', post().data)
            data['skip'] = ['dungeons']
            self.assertNotIn(b'data-replace="dungeons"', post().data)
            data['minutes'] = 481
            self.assertEqual(post().status_code, 400)

    def test_access(self):
        data = dict(minutes=60, goal='Progression', target='fish', access=[], ready=['fish'], skip=[])
        client = create_app().test_client()
        def response():
            return client.post('/planner', json=data, headers={'Origin':'http://localhost','X-TEO':'wallet'})
        with patch('teo.session_routes.read', return_value={'play':'Solo'}):
            self.assertNotIn(b'data-replace="fish"', response().data)
            data['access'] = ['EndOfDragons']
            self.assertIn(b'data-replace="fish"', response().data)
            data['ready'] = []
            self.assertNotIn(b'data-replace="fish"', response().data)

    def test_default_controls(self):
        client = create_app().test_client()
        for path in ('/settings', '/planner', '/'):
            html = client.get(path).get_data(as_text=True)
            self.assertEqual(html.count('/static/js/session_defaults.js'), 1)
            self.assertEqual(html.count('id="use-defaults"'), 1)
            self.assertEqual(html.count('id="save-defaults"'), int(path != '/'))
            if path != '/settings':
                self.assertLess(html.index('session_defaults.js'), html.index('/static/js/session.js'))

    def test_save_does_not_submit_planner(self):
        html = create_app().test_client().get('/planner').get_data(as_text=True)
        self.assertIn('type="button" id="save-defaults">Save as default', html)
        self.assertIn('type="button" id="use-defaults"', html)

    def test_quick_planner_separates_advanced_controls(self):
        html = create_app().test_client().get('/planner').get_data(as_text=True)
        quick, advanced = html.split('<div id="advanced" hidden>')
        self.assertIn('Plan my session', quick)
        self.assertIn('href="/settings/session"', quick)
        for marker in ('id="conversion"', 'id="auto-events"', 'name="repeat"', 'id="settings"'):
            self.assertNotIn(marker, quick)
            self.assertIn(marker, advanced)

    def test_session_options_entry_and_navigation(self):
        client = create_app().test_client()
        self.assertIn(b'href="/settings/session"', client.get('/settings').data)
        page = client.get('/settings/session')
        self.assertEqual(page.status_code, 200)
        self.assertIn(b'href="/settings" aria-current="page">Advanced Settings', page.data)
        self.assertIn(b'id="quick" hidden', page.data)
        self.assertIn(b'Apply and return to Planner', page.data)
        self.assertEqual(client.get('/settings/session', base_url='http://elsewhere.test').status_code, 403)
