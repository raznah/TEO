import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Thread
from unittest.mock import patch

from teo.knowledge import inventory


class ShutdownTests(unittest.TestCase):
    def test_stop_during_scan(self):
        started, release = Event(), Event()
        calls, errors = [], []

        def fetch(path, key=None):
            calls.append(path)
            if path == "account/bank":
                return [{"id": n, "count": 1} for n in range(1, 202)]
            started.set()
            release.wait(5)
            return []

        def run():
            try:
                inventory.scan(["bank"], "dummy")
            except inventory.WalletError as error:
                errors.append(str(error))

        with ThreadPoolExecutor(max_workers=1) as pool, patch.object(
            inventory, "_pool", pool
        ), patch.object(inventory, "_stopping", Event()), patch.object(inventory, "get", fetch):
            worker = Thread(target=run)
            worker.start()
            try:
                self.assertTrue(started.wait(3))
                inventory.stop_scans()
                with self.assertRaises(inventory.WalletError):
                    inventory.scan(["bank"], "dummy")
            finally:
                release.set()
                worker.join(5)
            self.assertFalse(worker.is_alive())
            self.assertTrue(errors)
            self.assertEqual(len(calls), 2)
