"""Live updates: is there a final the site doesn't have yet?

``python -m hike2vec check`` reads ESPN's scoreboard for the current week and compares its finished games with the
ones in docs/<league>/data/games.json. It needs only the standard library, so the live workflow can run it every
few minutes without installing anything, and only runs the (one-minute) refresh when a game has ended.
Exit code 0 = new finals (refresh), 1 = nothing new.
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEAGUE = os.environ.get("HIKE2VEC_LEAGUE", "nfl")
SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"


def finals_on_scoreboard() -> set[str]:
    req = urllib.request.Request(SCOREBOARD, headers={"User-Agent": "hike2vec-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    out = set()
    for e in d.get("events", []):
        st = (e.get("status") or {}).get("type") or {}
        if st.get("completed"):
            out.add(str(e["id"]))
    return out


def finals_on_site() -> set[str]:
    f = ROOT / "docs" / LEAGUE / "data" / "games.json"
    try:
        return {str(g["id"]) for g in json.loads(f.read_text())["results"]}
    except Exception:
        return set()


def check() -> bool:
    try:
        new = finals_on_scoreboard() - finals_on_site()
    except Exception as e:
        print(f"scoreboard unavailable: {e}")
        return False
    print(f"{len(new)} new final(s)" + (f": {', '.join(sorted(new))}" if new else ""))
    return bool(new)
