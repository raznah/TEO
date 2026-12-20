"""Authenticated, versioned updates. Never overwrite the running program."""
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from packaging.version import Version

REPO = "raznah/TEO"
API = f"https://api.github.com/repos/{REPO}/releases?per_page=100"
LIMIT = 150 * 1024 * 1024
TAG = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-(?:alpha|beta|rc)(?:\.[0-9]+)?)?")


def message(tag, path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").digest()
    return f"{REPO}/{tag}/TEO.exe\n".encode() + digest


def verify(folder, tag, public):
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public))
    key.verify((folder / "TEO.sig").read_bytes(), message(tag, folder / "TEO.exe"))


def newer(tag, current):
    if not isinstance(tag, str) or not TAG.fullmatch(tag):
        return False
    version = Version(tag)
    installed = Version(current)
    return version > installed and (installed.is_prerelease or not version.is_prerelease)


def candidate(releases, current):
    choices = []
    for item in releases:
        tag = item.get("tag_name")
        if item.get("draft") or not newer(tag, current):
            continue
        if item.get("prerelease") and not Version(current).is_prerelease:
            continue
        if {"TEO.exe", "TEO.sig"} <= {a["name"] for a in item["assets"]}:
            choices.append(tag)
    return max(choices, key=Version, default=None)


def request(url):
    return urlopen(Request(url, headers={"User-Agent": "TEO-desktop-updater"}), timeout=15)


def download(url, path, limit):
    with request(url) as response, path.open("xb") as out:
        while block := response.read(128 * 1024):
            limit -= len(block)
            if limit < 0:
                raise ValueError("Unexpected release asset size")
            out.write(block)


def check(root, current, public):
    with request(API) as response:
        tag = candidate(json.loads(response.read(4_000_000)), current)
    if not tag:
        return None
    target = root / tag
    if target.exists():
        verify(target, tag, public)
        return tag
    root.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        for name, limit in [("TEO.sig", 64), ("TEO.exe", LIMIT)]:
            download(f"https://github.com/{REPO}/releases/download/{tag}/{name}",
                     folder / name, limit)
        verify(folder, tag, public)
        folder.rename(target)
    return tag


def installed(root, current, public):
    if not root.is_dir():
        return None
    folders = [p for p in root.iterdir() if p.is_dir() and newer(p.name, current)]
    for folder in sorted(folders, key=lambda p: Version(p.name), reverse=True):
        try:
            verify(folder, folder.name, public)
        except (OSError, InvalidSignature, ValueError):
            continue
        return folder / "TEO.exe"
    return None
