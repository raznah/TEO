import os
import tempfile
import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge import farm_routes as farms
from teo.reasoning.farm_plan import options, value

EVENT = dict(id='wintersday', name='Wintersday', location='Divinity’s Reach')
HEADERS = {'Origin': 'http://localhost', 'X-TEO': 'wallet'}


class FarmTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        env = patch.dict(os.environ, LOCALAPPDATA=root.name)
        env.start()
        self.addCleanup(env.stop)
        self.client = create_app().test_client()

    def plan(self, quotes, event=EVENT, **kw):
        data = dict(minutes=120, goal='Profit', ready=[], access=[], skip=[], repeat=True)
        data.update(kw)
        with patch('teo.session_routes.get_current_festival', return_value=event), \
                patch.object(farms, 'quotes', return_value=quotes):
            response = self.client.post('/planner', json=data, headers=HEADERS)
            self.assertEqual(response.status_code, 200)
            return response.get_data(as_text=True)

    def test_profit_repeat(self):
        bids = {77604: (250, 32, 'now')}
        page = self.plan(bids)
        self.assertEqual(page.count('data-run="choir"'), 8)
        self.assertIn('0g 68s 00c', page)
        self.assertEqual(self.plan(bids, repeat=False).count('data-run="choir"'), 1)
        self.assertNotIn('data-replace="choir"', self.plan(bids, event=None))

    def test_demand(self):
        self.assertEqual(self.plan({77604: (250, 8, 'now')}).count('data-run="choir"'), 2)
        self.assertIsNone(value('amber', None, 0, 3, {96347:(100, 2, 'now')})[0])

    def test_daily(self):
        args = dict(access=['EndOfDragons'], ready=['catch','amber'], estimates={'amber':{'units':1}})
        page = self.plan({96347:(100, 1, 'now')}, **args)
        self.assertEqual(page.count('data-replace='), 1)
        page = self.plan({96347:(100, 30, 'now')}, **args)
        self.assertEqual(page.count('data-replace="catch"'), 1)
        self.assertNotIn('data-replace="catch"', self.plan({}, skip=['catch'], **args))

    def test_access(self):
        def available(access, prefs):
            return {r['key'] for r in options(prefs, access, EVENT) if not r['blocked']}
        self.assertNotIn('istan', available(['PathOfFire'], {}))
        self.assertNotIn('istan', available(['S4'], {}))
        self.assertIn('istan', available(['PathOfFire','S4'], {}))
        self.assertNotIn('istan', available(['PathOfFire','S4'], {'farm':'Exclude'}))
        self.assertNotIn('choir', available([], {'festival':'Exclude'}))
        self.assertNotIn('iron', available([], {'difficulty':'Easy'}))

    def test_balanced_variety(self):
        page = self.plan({77604:(250,100,'now')}, goal='Balanced')
        self.assertIn('data-replace="choir"', page)
        self.assertGreater(page.count('data-replace='), page.count('data-run="choir"'))

    def test_currency_only(self):
        page = self.plan({}, event=None, goal='Progression', target='istan', ready=['istan'],
                         estimates={'istan':{'currency':750}}, access=['S4','PathOfFire'])
        self.assertIn('750 · kept separate', page)
        self.assertIn('Estimated net · <strong>Unpriced</strong>', page)

    def test_fractal_sale(self):
        self.assertEqual(value('fractals',None,40,0,{75919:(1000,20,'now')})[0],1660)
        self.assertEqual(value('fractals',100,0,0,{75919:(1000,20,'now')})[0],85)

    def test_equipment(self):
        path = '/planner/equipment'
        self.assertEqual(self.client.post(path,json=['catch'],headers=HEADERS).status_code,400)
        self.assertEqual(self.client.post(path,json=['gather']).status_code,403)
        self.assertEqual(self.client.post(path,json=['gather'],headers=HEADERS).status_code,204)
        self.assertEqual(farms.remembered(), {'gather'})
        self.assertIn('data-save checked', create_app().test_client().get('/planner').get_data(as_text=True))
        self.client.post(path,json=[],headers=HEADERS)
        self.assertFalse(farms.remembered())

    def test_partial_quote(self):
        with patch.object(farms,'get',return_value=[{},None,{'id':77604,'buys':[{'quantity':5,'unit_price':80}]}]):
            self.assertEqual(set(farms._quotes(-3)),{77604})
        with patch.object(farms,'get',side_effect=OSError):
            self.assertEqual(farms._quotes(-4),{})

    def test_screenshot(self):
        with patch('teo.session_routes.read', return_value={'play':'Solo','difficulty':'Easy'}):
            page = self.plan({77604:(300,100,'16:53 UTC')}, access=['EndOfDragons'])
        self.assertIn('4 eligible routes · 1 priced', page)
        self.assertEqual(page.count('data-replace="choir"'), 1)
        self.assertEqual(page.count('data-run="choir"'), 8)
        for label in ('32 × Wintersday Gifts', '0g 81s 60c', '0g 40s 80c/h',
                      'Run schedule · 8 starts', 'Needs confirmation', 'Content access'):
            self.assertIn(label, page)

    def test_all_content_filters(self):
        from teo.knowledge.wallet import EXPANSIONS, SEASONS
        with patch('teo.session_routes.read', return_value={'play':'Solo','difficulty':'Easy'}):
            page = self.plan({}, access=list(EXPANSIONS | SEASONS))
        self.assertIn('Party size · 19', page)
        self.assertIn('Difficulty · 3', page)
        self.assertIn('Needs confirmation · 13', page)
        self.assertIn('4 eligible routes · 0 priced', page)

    def test_gate_daily(self):
        bids = {96722:(10000, 50, 'now')}
        page = self.plan(bids, ready=['jade'], access=['EndOfDragons'])
        self.assertEqual(page.count('data-run="jade"'), 1)
        self.assertIn('0g 85s 00c', page)
        for data in [dict(ready=['jade']), dict(access=['EndOfDragons']),
                     dict(ready=['jade'],access=['EndOfDragons'],skip=['jade'])]:
            self.assertNotIn('data-run="jade"', self.plan(bids, **data))

    def test_shared_rune_depth(self):
        args = dict(ready=['jade','zen'], access=['EndOfDragons'])
        page = self.plan({96722:(10000,3,'now')}, **args)
        self.assertIn('data-route="zen"',page)
        self.assertNotIn('data-route="jade"',page)
        self.assertIn('3g 40s 00c',self.plan({96722:(10000,4,'now')},**args))

    def test_defaults_and_overrides(self):
        bids = {19699:(100, 50, 'test'),74090:(100, 50, 'test')}
        args = dict(ready=['flax','iron'], access=['HeartOfThorns'])
        self.assertIn('0g 15s 30c',self.plan(bids,**args))
        page = self.plan(bids,estimates={'iron':{'units':5}},**args)
        self.assertIn('Player estimate',page)
        self.assertIn('0g 11s 05c',page)

    def test_offline(self):
        page = self.plan({}, event=None, ready=['gather'])
        self.assertIn('Insufficient data', page)
        self.assertIn('bid unavailable', page)
        self.assertIn('0 priced',page)

    def test_choice_chest_limits_and_demand(self):
        params = dict(minutes=180, access=['HeartOfThorns'], ready=['tarir','gerent'], event=None)
        for depth in (1, 2):
            html = self.plan({68063:(10000, depth, 'now')}, **params)
            self.assertEqual(html.count('Daily choice only'), depth)
            self.assertEqual(html.count('data-run="tarir"') + html.count('data-run="gerent"'), depth)
        self.assertNotIn('Daily choice only', self.plan({}, **params))
        self.assertNotIn('Daily choice only', self.plan({68063:(100, 2, 'now')}, access=['HeartOfThorns']))

    def test_sample_net_and_override(self):
        sample = dict(runsObserved=3, lootObserved=30002, cost=100)
        html = self.plan({}, event=None, ready=['riba'], estimates={'riba':sample})
        self.assertIn('10000c gross per run', html)
        self.assertIn('0g 84s 00c', html)
        sample['gross'] = 20000
        html = self.plan({}, event=None, ready=['riba'], estimates={'riba':sample})
        self.assertNotIn('Personal sample', html)
        self.assertIn('1g 69s 00c', html)

    def test_sample_replaces_repeated_gifts(self):
        page = self.plan({77604:(100,100,'now')}, estimates={'choir':dict(runsObserved=1,lootObserved=10000)})
        self.assertEqual(page.count('data-run="choir"'),1)
        self.assertIn('0g 85s 00c',page)

    def test_sample_validation(self):
        for bad in [dict(runsObserved=1),dict(lootObserved=0),dict(runsObserved=True,lootObserved=100)]:
            data = dict(minutes=120, goal='Profit', ready=['farm'], access=[], skip=[], estimates={'farm':bad})
            self.assertEqual(self.client.post('/planner',json=data,headers=HEADERS).status_code,400)

    def test_doric_requires_season_and_expansion(self):
        sample = {'doric':dict(runsObserved=2,lootObserved=10000)}
        for access in [[],['S3'],['HeartOfThorns'],['S3','HeartOfThorns']]:
            html = self.plan({},event=None,access=access,ready=['doric'],estimates=sample)
            self.assertEqual('data-run="doric"' in html,len(access)==2)

    def test_kourna_uses_whole_fish_and_costs(self):
        bids = {96347:(10000, 3, 'now')}
        page = self.plan(bids, event=None, ready=['kourna'],
                         access=['EndOfDragons','PathOfFire','S4'],
                         estimates={'kourna':{'cost':100}})
        self.assertIn('Low confidence',page)
        self.assertIn('2g 54s 00c',page)
        self.assertIn('3 × Ancient Ambergris',page)

    def test_kourna_access_and_readiness(self):
        all_access = {'EndOfDragons','PathOfFire','S4'}
        for missing in all_access:
            cards = options({}, all_access - {missing}, None)
            self.assertTrue(next(c for c in cards if c['key']=='kourna')['blocked'])
        self.assertNotIn('data-run="kourna"', self.plan({96347:(1000,3,'now')},access=list(all_access)))

    def test_easy_public_and_strict_solo(self):
        with patch('teo.session_routes.read', return_value={'play':'Solo + public events','difficulty':'Easy'}):
            page = self.plan({66670:(100,50,'now')},event=None,ready=['farm','keepers','dragon'])
            self.assertIn('0g 42s 50c',page)
            self.assertIn('Partial loot',page)
        with patch('teo.session_routes.read', return_value={'play':'Solo'}):
            self.assertNotIn('data-run="farm"',self.plan({66670:(100,50,'now')},ready=['farm']))

    def test_unidentified_gear_bids(self):
        bids = {85016:(200,54,'now'),84731:(100,54,'now')}
        self.assertEqual(value('dragon',None,0,0,bids)[0],4590)
        self.assertIsNone(value('keepers',None,0,0,bids)[0])
        bids[85016] = (200,53,'now')
        self.assertIsNone(value('dragon',None,0,0,bids)[0])

    def test_gear_shared_demand(self):
        for depth in (60,114):
            bids = {85016:(100,54,'now'),84731:(200,depth,'now'),83008:(300,60,'now')}
            page = self.plan(bids,event=None,ready=['dragon','keepers'],access=['PathOfFire','S4','S5'])
            self.assertIn('data-run="keepers"',page)
            self.assertEqual('data-run="dragon"' in page, depth==114)

    def test_measured_loot_replaces_defaults(self):
        page = self.plan({66670:(100,50,'now')}, event=None,ready=['farm'],
                         estimates={'farm':dict(runsObserved=2,lootObserved=20000)})
        self.assertIn('0g 85s 00c',page)
        self.assertNotIn('Partial loot',page)
        self.assertIn('Personal sample',page)

    def test_no_historical_riba_price(self):
        self.assertNotIn('data-run="riba"',self.plan({},event=None,ready=['riba']))

    def test_all_gear_variants_requested(self):
        with patch.object(farms,'get',return_value=[]) as fetch:
            farms._quotes(-200)
        for item in (85016,84731,83008,66670):
            self.assertIn(str(item),fetch.call_args.args[0])

    def test_kourna_is_tab_only(self):
        with patch('teo.session_routes.read', return_value={'play':'Solo','difficulty':'Easy'}):
            html = self.client.get('/planner').get_data(as_text=True)
        self.assertEqual(html.count('data-tab-ready'),1)
        section = html.split('data-key="kourna"')[1].split('</fieldset>')[0]
        self.assertIn('data-tab-ready',section)
        self.assertNotIn('data-save',section)
        self.assertNotIn('kourna',farms.REMEMBER)

    def test_compact_session_keeps_profit_and_confidence_visible(self):
        page = self.plan({96347:(10000,3,'now')}, event=None, ready=['kourna'],
                         access=['EndOfDragons','PathOfFire','S4'])
        before, details = page.split('<details class="reward-details">', 1)
        self.assertIn('Start with', before)
        self.assertIn('2g 55s 00c', before)
        self.assertIn('Low confidence', details.split('</summary>')[0])
        self.assertIn('3 × Ancient Ambergris', details.split('</details>')[0])
        self.assertIn('data-done="kourna"', details.split('</details>', 1)[1])

    def test_best_bid_limits_repeats(self):
        levels = [{'quantity':500,'unit_price':90}, {'quantity':9,'unit_price':100},
                  {'quantity':800,'unit_price':50}]
        with patch.object(farms, 'get', return_value=[{'id':77604,'buys':levels}]) as fetch:
            quotes = farms._quotes(-401)
        self.assertTrue(fetch.call_args.args[0].startswith('commerce/listings?ids='))
        self.assertEqual(quotes[77604][:2], (100, 9))
        self.assertEqual(value('choir', None, 0, 0, quotes)[2], 2)

    def test_insufficient_top_bid_leaves_fishing_unpriced(self):
        levels = [{'quantity':2,'unit_price':10000}, {'quantity':200,'unit_price':9000}]
        with patch.object(farms, 'get', return_value=[{'id':96347,'buys':levels}]):
            quotes = farms._quotes(-402)
        self.assertIsNone(value('kourna', None, 0, 0, quotes)[0])

    def test_invalid_or_aggregate_bids_are_not_counted(self):
        rows = [{'id':77604,'buys':{'quantity':99,'unit_price':90}},
                {'id':96347,'buys':[None, {}, {'quantity':True,'unit_price':100}]}]
        with patch.object(farms, 'get', return_value=rows):
            self.assertEqual(farms._quotes(-403), {})
