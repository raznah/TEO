import time
import unittest
from threading import Event, Lock
from unittest.mock import patch

from teo import create_app, wallet_routes as routes
from teo.knowledge import inventory, wallet


class BackgroundTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()
        self.token = 'a' * 32
        self.enterContext(patch.dict(routes._reviews, {}, clear=True))
        self.enterContext(patch.dict(routes._refreshes, {}, clear=True))
        self.enterContext(patch.dict(routes._recent_wallet, {}, clear=True))
        self.enterContext(patch.object(routes.wallet_key, 'read', return_value='dummy-key-only'))
        self.profile = self.enterContext(patch.object(routes.account_sources, 'read', return_value=None))
        self.read = self.enterContext(patch.object(wallet, 'read_wallet', return_value={'coin':123}))
        self.api = self.enterContext(patch.object(inventory, 'get', return_value=[]))
        self.enterContext(patch.object(inventory, 'rules', return_value={}))

    def post(self, **data):
        data.setdefault('token', self.token)
        return self.client.post('/wallet/background', json=data,
            headers={'Origin':'http://localhost', 'X-TEO':'wallet'})

    def finish(self):
        for _ in range(250):
            result = self.post().json
            if result.get('done'):
                return result
            time.sleep(.01)
        self.fail('Background job did not finish')

    def test_duplicates_and_live_progress(self):
        release, started = Event(), Event()
        def fetch(*args):
            started.set()
            release.wait(3)
            return []
        self.api.side_effect = fetch
        try:
            self.assertEqual(self.post(start=True, sources=['bank']).json['total'], 2)
            self.assertTrue(started.wait(2))
            self.assertEqual(self.post(start=True).json['progress'][0]['name'], 'Wallet')
            self.assertEqual(self.post(start=True, token='b'*32).status_code, 409)
        finally:
            release.set()
        result = self.finish()
        self.assertIn(result['review'], routes._reviews)
        self.assertEqual(len(result['progress']), 2)
        self.assertNotIn('balances', result)
        self.read.assert_called_once()
        self.api.assert_called_once()

    def test_partial(self):
        self.api.side_effect = lambda path,key: [] if path=='account/bank' else self.fail_source()
        self.post(start=True, sources=['bank','materials'])
        result = self.finish()
        self.assertEqual(sum(r['ok'] for r in result['progress']), 2)
        self.assertTrue(routes._reviews[result['review']][1]['partial'])

    def fail_source(self):
        raise wallet.WalletError('unavailable')

    def test_invalid_selection(self):
        self.assertEqual(self.post(start=True, key='one-time').status_code,409)
        self.assertEqual(self.post(start=True, sources=['bank','bank']).status_code,400)
        self.assertEqual(self.post(start=True, review='missing').status_code,409)
        self.assertEqual(self.post(token='bad').status_code,400)
        self.assertEqual(self.post().status_code,410)
        self.read.assert_not_called()

    def test_changed_account_cannot_publish(self):
        job = dict(done=False, progress=[], total=1)
        routes._refreshes[self.token] = job
        with routes._key_lock:
            routes._invalidate_reviews()
        routes._refresh_worker(self.token, job, 'dummy', [], [])
        self.assertFalse(routes._recent_wallet)
        self.assertEqual(self.post().status_code,410)

    def test_unavailable_wallet_does_not_skip_inventory(self):
        self.read.side_effect = wallet.WalletError('unavailable')
        self.post(start=True,sources=['bank'])
        result = self.finish()
        self.assertEqual([r['ok'] for r in result['progress']], [False, True])
        self.assertNotIn('ticket', result)
        self.assertIn('review', result)

    def test_bounded_parallel_character_reads(self):
        names = [str(n) for n in range(9)]
        profile = dict(sources=[], characters=names)
        self.profile.return_value = profile
        lock, four = Lock(), Event()
        active = peak = 0
        def fetch(path,key):
            nonlocal active, peak
            if path == 'characters':
                return names
            with lock:
                active += 1
                peak = max(active, peak)
                if active == 4:
                    four.set()
            four.wait(1)
            with lock:
                active -= 1
            return {'bags':[]}
        self.api.side_effect = fetch
        self.post(start=True,selection=profile)
        result = self.finish()
        self.assertEqual(peak,4)
        self.assertEqual(len(result['progress']),10)
        self.assertEqual(result['total'],10)
