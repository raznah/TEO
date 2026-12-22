import os
import tempfile
import unittest
from unittest.mock import patch

from teo import create_app
from teo.knowledge import account_capabilities as account, farm_routes
from teo.knowledge.wallet import WalletError

HEADERS = {'Origin':'http://localhost', 'X-TEO':'wallet'}
PATH = '/wallet/capabilities'
KEY = 'temporary-test-value'


class CapabilityTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=tmp))
        self.client = create_app().test_client()
        self.store = self.enterContext(patch('teo.wallet_routes.wallet_key'))
        self.store.read.return_value = 'saved-test-value'
        self.fetch = self.enterContext(patch.object(account, 'get'))

    def scan(self, *sections, **options):
        return self.client.post(PATH, json=dict(sections=sections, **options), headers=HEADERS)

    def test_settings_is_private_and_manual(self):
        response = self.client.get('/settings')
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response.headers['Cache-Control'])
        self.assertIn(b'href="/settings" aria-current="page"', response.data)
        self.assertIn(b'id="save-defaults"', response.data)
        self.assertIn(b'id="content-access"', response.data)
        self.assertEqual(self.client.get('/settings', base_url='http://elsewhere.test').status_code, 403)
        self.fetch.assert_not_called()
        self.store.read.assert_not_called()

    def test_manual_without_key(self):
        response = self.client.get(PATH)
        self.assertIn(b'Save for Planner',response.data)
        self.assertIn('no-store',response.headers['Cache-Control'])
        self.assertIn("frame-ancestors 'none'",response.headers['Content-Security-Policy'])
        self.store.read.assert_not_called()
        self.fetch.assert_not_called()

    def test_origin_guard(self):
        self.assertEqual(self.client.post(PATH,json={'sections':['mounts']}).status_code,403)
        self.assertEqual(self.client.get(PATH,base_url='http://elsewhere.test').status_code,403)
        self.assertEqual(self.scan('account/bank').status_code,400)
        self.assertEqual(self.scan().status_code,400)
        self.fetch.assert_not_called()

    def test_existing_wallet_only(self):
        self.fetch.return_value = {'permissions':['account','wallet','inventories']}
        result = self.scan('mounts','masteries','characters').get_json()
        self.assertEqual(self.fetch.call_count,1)
        self.assertTrue(all(v['state']=='permission' for v in result['sections'].values()))
        self.store.save.assert_not_called()

    def test_missing_key(self):
        self.store.read.return_value = None
        self.assertEqual(self.scan('mounts').status_code,400)
        self.fetch.assert_not_called()

    def test_temporary_no_roster(self):
        self.fetch.side_effect = [{'permissions':['account','characters','unlocks']},['roller_beetle','raptor']]
        response = self.scan('mounts',key=KEY)
        self.assertEqual(response.get_json()['sections']['mounts']['rows'],['Raptor','Roller Beetle'])
        self.assertNotIn(KEY.encode(),response.data)
        self.assertEqual([c.args[0] for c in self.fetch.call_args_list],['tokeninfo','account/mounts/types'])
        self.store.save.assert_not_called()
        self.store.read.assert_not_called()

    def test_missing_permission_does_not_block_masteries(self):
        self.fetch.side_effect = [{'permissions':['progression']},[{'id':1,'level':0},{'id':2}],
                                  [{'id':1,'name':'Fishing','levels':[{'name':'First'},{'name':'Second'}]}]]
        result = self.scan('masteries','characters').get_json()
        self.assertEqual(result['sections']['characters']['permission'],'characters')
        self.assertIn('Fishing 1/2',result['fishing'])
        self.assertEqual(len(result['sections']['masteries']['rows']),1)
        self.assertEqual(self.fetch.call_args_list[-1].args,('masteries?ids=all&lang=en',))

    def test_unavailable_definitions(self):
        self.fetch.side_effect = [{'permissions':['progression']},[{'id':21,'level':3}],WalletError()]
        result = self.scan('masteries').get_json()
        self.assertEqual(result['sections']['masteries']['rows'][0]['trained'],4)
        self.assertIn('unconfirmed',result['fishing'])

    def test_failure_isolated(self):
        self.fetch.side_effect = [{'permissions':['unlocks','progression']}, WalletError(KEY), []]
        result = self.scan('mounts','masteries')
        self.assertNotIn(KEY.encode(),result.data)
        self.assertEqual(result.get_json()['sections']['mounts']['state'],'unavailable')
        self.assertEqual(result.get_json()['sections']['masteries']['state'],'ok')

    def test_core_only(self):
        self.fetch.side_effect = [{'permissions':['characters']},['Fée Test'],
            {'name':'Fée Test','level':80,'profession':'Guardian','guild':'never-render'}]
        result = self.scan('characters')
        self.assertEqual(self.fetch.call_args_list[-1].args[0],'characters/F%C3%A9e%20Test/core')
        self.assertNotIn(b'never-render',result.data)
        self.assertEqual(result.get_json()['sections']['characters']['rows'][0]['profession'],'Guardian')

    def test_missing_character(self):
        self.fetch.side_effect = [{'permissions':['characters']},['Foo'],WalletError(KEY)]
        row = self.scan('characters').get_json()['sections']['characters']['rows'][0]
        self.assertEqual(row,dict(name='Foo',level=None,profession=None))

    def test_credentials_error(self):
        self.store.read.side_effect = OSError(KEY)
        result = self.scan('mounts')
        self.assertEqual(result.status_code,503)
        self.assertNotIn(KEY.encode(),result.data)

    def test_settings_remain_manual(self):
        farm_routes.remember({'fish'})
        self.fetch.side_effect = [{'permissions':['unlocks']},['skyscale']]
        self.scan('mounts')
        self.assertEqual(farm_routes.remembered(),{'fish'})
        self.assertIn(b'value="fish" autocomplete="off" checked',self.client.get(PATH).data)
        self.assertNotIn(b'value="catch"',self.client.get(PATH).data)
