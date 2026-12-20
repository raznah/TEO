import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from desktop import updates
from desktop.launcher import serve


def release(tag, **extra):
    return dict(tag_name=tag, assets=[{"name": "TEO.exe"}, {"name": "TEO.sig"}], **extra)


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes_raw().hex()

    def test_channels(self):
        versions = [release("v1.1.0-beta.2"), release("v1.0.2"), release("v1.0.10"),
                    release("v9.0.0", draft=True), release("v2.0.0", prerelease=True)]
        self.assertEqual(updates.candidate(versions, "v1.0.0"), "v1.0.10")
        self.assertEqual(updates.candidate(versions[:3], "v0.1.0-alpha"), "v1.1.0-beta.2")

    def test_skip_missing_and_unsafe(self):
        for row in [release("v0.1.0"), release("v1.1.0/../x"), release("v0.0.1"),
                    dict(tag_name="v2.0.0", assets=[{"name": "TEO.exe"}])]:
            self.assertIsNone(updates.candidate([row], "v0.1.0"))

    def stage(self, tag, body):
        source = self.root / "sample"
        source.write_bytes(b"test bytes")
        signature = self.key.sign(updates.message(tag, source))
        replies = [io.BytesIO(json.dumps([release(tag)]).encode()), io.BytesIO(signature), io.BytesIO(body)]
        with patch.object(updates, "request", side_effect=replies):
            return updates.check(self.root, "v0.1.0-alpha", self.public)

    def test_relaunch_rechecks(self):
        tag = self.stage("v0.1.1", b"test bytes")
        exe = updates.installed(self.root, "v0.1.0-alpha", self.public)
        self.assertEqual(exe, self.root / tag / "TEO.exe")
        exe.write_bytes(b"modified")
        self.assertIsNone(updates.installed(self.root, "v0.1.0-alpha", self.public))

    def test_reject_modified_download(self):
        with self.assertRaises(InvalidSignature):
            self.stage("v0.2.0", b"changed")
        self.assertFalse((self.root / "v0.2.0").exists())

    def test_reject_relabelled_version(self):
        self.stage("v0.2.0", b"test bytes")
        (self.root / "v0.2.0").rename(self.root / "v0.3.0")
        self.assertIsNone(updates.installed(self.root, "v0.1.0-alpha", self.public))

    def test_alpha_upgrade(self):
        tag = "v0.1.0-alpha.1"
        self.assertEqual(self.stage(tag, b"test bytes"), tag)
        self.assertEqual(updates.installed(self.root, "v0.1.0-alpha", self.public),
                         self.root / tag / "TEO.exe")
        self.assertIsNone(updates.installed(self.root, tag, self.public))

    def test_dashboard_status(self):
        state = ["Checking GitHub…"]
        server, url = serve("v0.1.0-alpha.1", lambda: state[0])
        self.addCleanup(server.close)
        self.addCleanup(server.task_dispatcher.shutdown)
        for text in ("Checking GitHub…", "Up to date", "Automatic updates off"):
            state[0] = text
            with urlopen(url + "desktop/update-status", timeout=4) as response:
                self.assertEqual(response.headers["Cache-Control"], "no-store")
                self.assertEqual(json.load(response), {"version": "v0.1.0-alpha.1", "status": text})

    def test_server(self):
        server, url = serve("v0.1.0-alpha")
        self.addCleanup(server.close)
        self.addCleanup(server.task_dispatcher.shutdown)
        self.assertTrue(url.startswith("http://127.0.0.1:"))
        with urlopen(url, timeout=4) as page:
            self.assertIn(b"v0.1.0-alpha", page.read())
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(url, headers={"Host": "invalid.example"}), timeout=4)
        self.assertEqual(err.exception.code, 400)
