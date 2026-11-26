"""Tiny polite HTTP layer with retries and on-disk caching."""
from __future__ import annotations

import gzip
import os
import json
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

from .config import HOST_MIN_INTERVAL, USER_AGENT

_local = threading.local()
_last: dict[str, float] = {}
_lock = threading.Lock()


def _session() -> requests.Session:
    s = getattr(_local, "s", None)
    if s is None:
        s = _local.s = requests.Session()
        s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return s


def _throttle(url: str):
    host = urlparse(url).hostname or ""
    gap = next((v for h, v in HOST_MIN_INTERVAL.items() if host == h or host.endswith("." + h)), 0.0)
    if not gap:
        return
    with _lock:
        wait = _last.get(host, 0.0) + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()


def get(url: str, *, timeout: int = 60, retries: int = 4, backoff: float = 2.0) -> requests.Response:
    last = None
    for i in range(retries):
        try:
            _throttle(url)
            r = _session().get(url, timeout=timeout)
            if r.status_code == 200:
                return r
            if r.status_code in (400, 403, 404):
                r.raise_for_status()
            last = RuntimeError(f"HTTP {r.status_code} for {url}")
        except requests.HTTPError:
            raise
        except Exception as e:  # network hiccup
            last = e
        time.sleep(backoff * (2 ** i))
    raise RuntimeError(f"failed GET {url}: {last}")


def get_json(url: str, **kw):
    return get(url, **kw).json()


def read_gz(path: Path):
    with gzip.open(path, "rt", encoding="utf8") as f:
        return json.load(f)


def write_gz(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    with gzip.open(tmp, "wt", encoding="utf8") as f:
        json.dump(data, f, separators=(",", ":"))
    tmp.replace(path)


def cached_json(url: str, path: Path, *, refresh: bool = False):
    """JSON cached gzip-compressed on disk; on a failed refresh the last good copy is used."""
    if path.exists() and not refresh:
        return read_gz(path)
    try:
        data = get_json(url)
    except Exception as e:
        if path.exists():
            print(f"  WARNING: refresh failed for {url} ({e}); using cached copy")
            return read_gz(path)
        raise
    write_gz(path, data)
    return data
