import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from teo import create_app, wallet_routes as routes
from teo.knowledge import inventory, wallet, account_sources


class AccountRefreshTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(inventory, 'RULES', Path(folder) / 'rules.json'))
        self.enterContext(patch.dict(routes._reviews, {}, clear=True))
        self.enterContext(patch.dict(routes._recent_wallet, {}, clear=True))
        self.key = self.enterContext(patch.object(routes.wallet_key, 'read', return_value='saved-test-key'))
        self.api = self.enterContext(patch.object(inventory, 'get', return_value=[]))
        self.read = self.enterContext(patch.object(wallet, 'read_wallet', return_value={'coin': 5}))
        routes._reviews['scan'] = (['bank'], dict(oneTime=False, characters=['Hero']))

    def post(self, url, **data):
        return self.client.post('/wallet/'+url, json=data,
            headers={'Origin':'http://localhost', 'X-TEO':'wallet'})

    def test_opt_in_and_forget(self):
        self.assertIsNone(self.post('sources').json['selection'])
        self.post('sources', action='save', review='scan')
        routes._reviews.clear()
        self.assertEqual(self.post('sources').json['selection'], dict(sources=['bank'],characters=['Hero']))
        self.assertNotIn('saved-test-key', account_sources.path().read_text())
        self.api.assert_not_called()
        self.post('sources', action='forget')
        self.assertFalse(account_sources.path().exists())

    def test_key_isolation(self):
        self.post('sources', action='save', review='scan')
        self.key.return_value='other-test-key'
        self.assertIsNone(self.post('sources').json['selection'])

    def test_temporary_scan_rejected(self):
        routes._reviews['scan'][1]['oneTime'] = True
        self.assertEqual(self.post('sources',action='save', review='scan').status_code,409)
        self.assertEqual(self.post('inventory',action='account',key='test',sources=['bank']).status_code,400)
        self.api.assert_not_called()

    def test_partial_refresh(self):
        profile = self.post('sources', action='save', review='scan').json['selection']
        self.api.side_effect = lambda path,key: ['Other'] if path=='characters' else []
        result = self.post('inventory',action='account',selection=profile,sources=['materials']).json
        self.assertEqual([(r['name'],r['ok']) for r in result['progress']], [('Bank',True),('Hero',False)])
        self.assertTrue(all(r['checked']>0 for r in result['progress']))
        self.assertEqual([c.args[0] for c in self.api.call_args_list],['characters','account/bank'])
        review = self.post('inventory/review',review=result['review'],sources=['bank'],mapOnly=True)
        self.assertTrue(review.json['partial'])

    def test_changed_selection_rejected(self):
        self.post('sources',action='save',review='scan')
        self.assertEqual(self.post('inventory',action='account',selection=None,sources=['bank']).status_code,409)
        self.api.assert_not_called()

    def test_failed_inventory_has_no_new_review(self):
        self.api.side_effect = wallet.WalletError('Unavailable')
        result = self.post('inventory',action='account',sources=['bank']).json
        self.assertFalse(result['progress'][0]['ok'])
        self.assertNotIn('review',result)

    def test_navigation_cache(self):
        ticket = self.post('refresh',session=True).json['ticket']
        self.assertTrue(self.post('refresh',session=True,reuse=ticket).json['reused'])
        self.assertEqual(self.read.call_count,1)
        routes._recent_wallet['data']['checked'] -= 301000
        self.post('refresh',session=True,reuse=ticket)
        self.post('refresh',session=True)
        self.assertEqual(self.read.call_count,3)

    def test_temporary_wallet_never_cached(self):
        self.post('refresh',session=True)
        self.post('import',key='other')
        self.assertFalse(routes._recent_wallet)

    def test_ticket_does_not_cross_keys(self):
        ticket = self.post('refresh',session=True).json['ticket']
        self.key.return_value='different-key'
        result = self.post('refresh',session=True,reuse=ticket).json
        self.assertNotEqual(ticket,result['ticket'])
        self.assertNotIn('owner',result)
