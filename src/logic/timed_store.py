"""Keep manually recorded timed runs separate for each server, seed and slot."""

import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile


def review_file(folder, address, seed, team, slot):
    identity = json.dumps([address, seed, team, slot]).encode("utf-8")
    return Path(folder) / f"{sha256(identity).hexdigest()}.json"


def load_runs(path):
    try:
        return {(dungeon, spec) for dungeon, spec in json.loads(path.read_text(encoding="utf-8"))}
    except FileNotFoundError:
        return set()


def save_runs(path, runs):
    save_entries(path, runs)


def save_entries(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        json.dump(sorted(entries), output)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
