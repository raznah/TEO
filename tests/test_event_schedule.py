from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from teo import create_app
from teo.reasoning.session_plan import choose, EVENTS


def row(key, duration=20, extra=5, net=100):
    return dict(key=key, total=duration+extra, extra=extra, net=net, score=1)


class ScheduleTests(TestCase):
    def schedule(self, rows, minute, budget):
        steps, _ = choose(rows, budget, minute, 'Profit', '')
        cursor = minute
        for step in steps:
            cursor += step.get('wait', 0)
            if step['key'] in EVENTS:
                self.assertEqual((cursor + step['extra']) % 120, EVENTS[step['key']])
            cursor += step['total']
        self.assertLessEqual(cursor, minute + budget)
        return [s['key'] for s in steps]

    def test_screenshot(self):
        rows = [row('catch',30), row('tarir'), row('gerent'), row('jade',10)]
        self.assertEqual(self.schedule(rows, 22*60+22, 120), ['gerent','tarir','catch','jade'])

    def test_missed_setup(self):
        self.assertEqual(self.schedule([row('gerent')], 26, 120), [])
        self.assertEqual(self.schedule([row('gerent')], 25, 25), ['gerent'])

    def test_midnight_and_gap(self):
        self.assertEqual(self.schedule([row('gerent'),row('a',15)], 1435,55), ['a','gerent'])

    def test_long_setup_and_no_double_daily(self):
        self.assertEqual(self.schedule([row('tarir',extra=11),row('gerent',net=200)],0,95), ['gerent'])
        self.assertEqual(len(self.schedule([row(k) for k in EVENTS], 0,480)),3)

    def test_three_events_and_no_overlap(self):
        for minute in range(120):
            self.schedule([row(k) for k in EVENTS]+[row('a',10),row('b',30)], minute, 120)

    def test_deadline_and_completed(self):
        client = create_app().test_client()
        args = dict(minutes=120,goal='Profit',ready=['tarir','gerent'],access=['HeartOfThorns'],
                    skip=['gerent'], deadline=int(datetime(2026,12,23,0,22,tzinfo=timezone.utc).timestamp()))
        headers = {'Origin':'http://localhost','X-TEO':'wallet'}
        with patch('teo.session_routes.datetime') as clock, patch('teo.session_routes.read',return_value={}), \
                patch('teo.session_routes.get_current_festival',return_value=None), \
                patch('teo.session_routes.farms.quotes',return_value={68063:(10000,10,'now')}):
            clock.now.return_value = datetime(2026,12,22,22,31,tzinfo=timezone.utc)
            response = client.post('/planner',json=args,headers=headers)
            self.assertIn(b'data-start="2026-12-22T23:00:00+00:00"',response.data)
            self.assertNotIn(b'data-run="gerent"',response.data)
            self.assertIn(str(args['deadline']).encode(),response.data)
            args['deadline'] = 1
            self.assertEqual(client.post('/planner',json=args,headers=headers).status_code,409)
