import fcntl
import hashlib
import json
import os
import time
from contextlib import contextmanager

STALE_SECONDS = 24 * 3600


def folder(data):
    return os.path.join(data, "sessions")


def path(data, session_id):
    name = hashlib.sha256(session_id.encode()).hexdigest()[:24]
    return os.path.join(folder(data), f"{name}.json")


def read(file):
    try:
        with open(file, encoding="utf-8") as handle:
            found = json.load(handle)
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


@contextmanager
def opened(data, session_id):
    if not data:
        yield {}
        return
    os.makedirs(folder(data), exist_ok=True)
    file = path(data, session_id)
    with open(os.path.join(folder(data), ".lock"), "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = read(file)
        before = json.dumps(state, sort_keys=True)
        yield state
        if json.dumps(state, sort_keys=True) != before:
            temporary = f"{file}.tmp"
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump(state, handle)
            os.replace(temporary, file)


def remove(data, session_id):
    if data and os.path.exists(path(data, session_id)):
        os.remove(path(data, session_id))


def sweep(data):
    if not data or not os.path.isdir(folder(data)):
        return
    for name in os.listdir(folder(data)):
        file = os.path.join(folder(data), name)
        if name != ".lock" and time.time() - os.path.getmtime(file) > STALE_SECONDS:
            os.remove(file)
