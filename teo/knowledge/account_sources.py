"""One explicitly saved inventory selection per local user. No balances or keys on disk."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import inventory


def path():
    return inventory.RULES.with_name('account-sources.json')


def forget():
    path().unlink(missing_ok=True)


def save(key, sources, characters):
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False, mode='w', encoding='utf8') as stream:
        temp = Path(stream.name)
        json.dump(dict(owner=sha256(key.encode()).hexdigest(), sources=sources,
                       characters=characters), stream)
    try:
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


def read(key):
    if not key:
        return None
    try:
        data = json.loads(path().read_text(encoding='utf8'))
        if data['owner'] != sha256(key.encode()).hexdigest():
            return None
        return dict(sources=data['sources'], characters=data['characters'])
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return None
