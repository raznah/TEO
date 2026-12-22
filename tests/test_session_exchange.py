import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge.wallet import ITEMS

EVENT = dict(id='wintersday', name='Wintersday', location='Divinity’s Reach')
HEADERS = {'Origin':'http://localhost', 'X-TEO':'wallet'}


class SessionExchangeTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()
        self.market = {k: 10000 for k in ITEMS}
        self.bids = {}
        self.cfg = dict(vendors=['istan','ember','fen'], minutes=5, vm=1, um=1)
        self.data = dict(minutes=120, goal='Profit', ready=['istan','sands'],
                         access=['S4','PathOfFire','S3','HeartOfThorns'],
                         estimates={'istan':{'currency':120},'sands':{'currency':140}},
                         skip=[], conversion=self.cfg)

    def plan(self, status=200, event=None):
        with patch('teo.session_routes.read', return_value={}), \
             patch('teo.session_routes.get_current_festival', return_value=event), \
             patch('teo.session_routes.exchange_prices', return_value=(self.market,'TEST UTC')), \
             patch('teo.session_routes.farms.quotes', return_value=self.bids):
            r = self.client.post('/planner',json=self.data,headers=HEADERS)
            self.assertEqual(r.status_code,status)
            return r.get_data(as_text=True)

    def test_pool_and_vendor_time(self):
        page = self.plan()
        self.assertIn('1 × Trophy Shipment',page)
        self.assertIn('260 earned · 250 used · 10 kept',page)
        self.assertIn('55 min planned',page)
        self.assertIn('Vendor cost 1g 00s 00c',page)
        self.assertEqual(page.count('data-run="istan"'),1)
        self.assertEqual(page.count('data-run="sands"'),1)
        self.data['minutes'] = 54
        self.assertNotIn('× Trophy Shipment',self.plan())

    def test_no_wallet_topup(self):
        self.data['estimates']['istan']['currency'] = 109
        self.data['wallet'] = {'volatile':100000}
        self.assertNotIn('× Trophy Shipment',self.plan())

    def test_access_and_limits(self):
        self.data['access'] = ['PathOfFire']
        self.assertNotIn('× Trophy Shipment',self.plan())
        self.data['access'].append('S4')
        self.cfg['orbs'] = 124
        self.assertNotIn('× Trophy Shipment',self.plan())
        self.cfg.update(orbs=250,vm=0)
        self.assertNotIn('× Trophy Shipment',self.plan())

    def test_pool_does_not_duplicate(self):
        self.data['estimates'] = {k:{'currency':250} for k in ('istan','sands')}
        self.assertEqual(self.plan().count('1 × Trophy Shipment'),1)
        self.cfg['vm'] = 2
        self.assertIn('2 × Trophy Shipment',self.plan())

    def test_missing_and_loss(self):
        self.market = {}
        self.assertNotIn('× Trophy Shipment',self.plan())
        self.market = {k:1 for k in ITEMS}
        self.assertNotIn('× Trophy Shipment',self.plan())

    def test_no_override_double_count(self):
        self.data['estimates']['istan']['gross'] = 10000
        page = self.plan()
        self.assertNotIn('× Trophy Shipment',page)
        self.assertIn('0g 85s 00c',page)

    def test_only_new_berries(self):
        self.data.update(ready=['berry'],estimates={'berry':{'currency':999,'bushes':25}})
        self.assertNotIn('× Magic-Warped Bundle', self.plan())
        self.cfg['consume'] = True
        page = self.plan()
        self.assertIn('500 earned · 500 used · 0 kept',page)
        self.assertIn('1 × Magic-Warped Bundle',page)
        self.assertIn('Natto',page)
        self.cfg['vendors'] = ['ember']
        self.assertNotIn('× Magic-Warped Bundle', self.plan())

    def test_karma_uses_shared_tiers(self):
        self.data.update(ready=[],repeat=True,minutes=65)
        self.cfg.update(karma=True,used=0)
        self.bids = {77604:(300,100,'test')}
        page = self.plan(event=EVENT)
        self.assertIn('4 runs',page)
        self.assertIn('8,000 earned · 7,000 used · 1,000 kept',page)
        self.assertIn('10 × Wintersday Gift',page)
        self.assertIn('0g 66s 30c',page)
        self.cfg['used'] = 100
        self.assertNotIn('Potential currency conversion',self.plan(event=EVENT))
        self.assertNotIn('× Wintersday Gift',self.plan())

    def test_bid_depth(self):
        self.data.update(ready=[],repeat=False,minutes=30)
        self.cfg.update(karma=True)
        self.bids = {77604:(300,5,'test')}
        self.assertIn('1 × Wintersday Gift',self.plan(event=EVENT))

    def test_combined_costs(self):
        self.data['estimates']['istan']['cost'] = 500
        self.data['estimates']['sands']['cost'] = 500
        self.assertIn('Farm costs · −0g 10s 00c',self.plan())

    def test_thunderhead(self):
        self.data.update(ready=['peaks'])
        self.assertIn('296 earned · 250 used · 46 kept',self.plan())

    def test_sample(self):
        self.data.update(ready=['amber'],access=['EndOfDragons'],
                         estimates={'amber':{'sampleCount':5,'sampleMinutes':60}})
        self.bids = {96347:(10000,20,'test')}
        page = self.plan()
        self.assertIn('2 × Ancient Ambergris',page)
        self.assertIn('Personal sample',page)
        self.assertIn('1g 70s 00c',page)

    def test_invalid_conversion(self):
        for key,bad in [('vm',-1),('minutes',0),('vendors',['other']),('used',101),('orbs',251)]:
            self.data['conversion'] = {key:bad}
            self.plan(400)
