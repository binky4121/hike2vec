"""Live updates: is there a final the site doesn't have yet, and are games still going?

GitHub's scheduled workflows are best-effort (a new repo's 10-minute cron can go hours without firing), so the live
workflow doesn't rely on its schedule alone:

* ``python -m hike2vec watch [minutes]`` polls ESPN's scoreboard every minute while games are in progress or kick off
  within two hours, and exits 0 as soon as a game has ended that the site doesn't have (exit 1 if nothing new when it
  stops: no games near, or time is up). The workflow then refreshes, commits and deploys.
* ``python -m hike2vec active [minutes]`` exits 0 if a game is in progress or kicks off within that many minutes.
  At the end of every live run the workflow uses it to start its own next run, so one cron firing carries the
  updates through a whole slate of games.
* ``python -m hike2vec check`` is a single look (exit 0 = new finals).

Only the standard library is used, so none of this needs the dependencies installed.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEAGUE = os.environ.get("HIKE2VEC_LEAGUE", "nfl")
SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
NFL_TEAMS = {str(i) for i in range(1, 31)} | {"33", "34"}   # ESPN ids of the 32 clubs (Pro Bowl teams excluded)
POLL_SECONDS = 60


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "hike2vec-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def scoreboard(now: dt.datetime | None = None) -> list[dict]:
    """This week's games plus anything dated yesterday or today (UTC): id, state (pre/in/post), kickoff."""
    now = now or dt.datetime.now(dt.timezone.utc)
    days = [f"{(now - dt.timedelta(days=k)):%Y%m%d}" for k in (1, 0)]   # ESPN's NFL scoreboard takes one date at a time
    events: dict[str, dict] = {}
    for url in [SCOREBOARD] + [f"{SCOREBOARD}?dates={d}" for d in days]:
        try:
            d = _get(url)
        except Exception as e:
            print(f"  scoreboard {url}: {e}")
            continue
        for e in d.get("events", []):
            c = (e.get("competitions") or [{}])[0]
            teams = {str((x.get("team") or {}).get("id")) for x in c.get("competitors", [])}
            stype = (e.get("season") or {}).get("type")
            if stype not in (2, 3) or not teams <= NFL_TEAMS:
                continue                                   # preseason, Pro Bowl
            st = (e.get("status") or {}).get("type") or {}
            try:
                kick = dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00"))
            except Exception:
                kick = None
            events[str(e["id"])] = {"id": str(e["id"]), "state": st.get("state"), "completed": bool(st.get("completed")),
                                    "kickoff": kick, "name": e.get("shortName")}
    return list(events.values())


def finals_on_site() -> set[str]:
    f = ROOT / "docs" / LEAGUE / "data" / "games.json"
    try:
        return {str(g["id"]) for g in json.loads(f.read_text())["results"]}
    except Exception:
        return set()


def new_finals(events: list[dict]) -> list[dict]:
    have = finals_on_site()
    return [e for e in events if e["completed"] and e["id"] not in have]


def is_active(events: list[dict], within_min: float, now: dt.datetime | None = None) -> bool:
    now = now or dt.datetime.now(dt.timezone.utc)
    soon = now + dt.timedelta(minutes=within_min)
    return any(e["state"] == "in" or (e["state"] == "pre" and e["kickoff"] and now - dt.timedelta(minutes=30) <= e["kickoff"] <= soon)
               for e in events)


def check() -> bool:
    ev = scoreboard()
    new = new_finals(ev)
    print(f"{len(new)} new final(s)" + (": " + ", ".join(e["name"] or e["id"] for e in new) if new else ""))
    return bool(new)


def active(within_min: float = 120) -> bool:
    ev = scoreboard()
    a = is_active(ev, within_min)
    live = [e["name"] for e in ev if e["state"] == "in"]
    print(f"games in progress: {', '.join(live) or 'none'}; active within {within_min:g} min: {a}")
    return a


def watch(max_min: float = 45, lead_min: float = 120) -> bool:
    """Poll until a new final appears (True), or until nothing is in progress or kicking off within ``lead_min``
    minutes, or ``max_min`` minutes pass (False). ``lead_min`` matches the window the workflow uses to start its next
    run, so a run never ends early only to be restarted at once."""
    t0 = time.time()
    while True:
        ev = scoreboard()
        new = new_finals(ev)
        if new:
            print(f"new final(s): {', '.join(e['name'] or e['id'] for e in new)}")
            return True
        elapsed = (time.time() - t0) / 60
        if not is_active(ev, lead_min):
            print(f"no games in progress or starting within {lead_min:g} min; stopping after {elapsed:.0f} min")
            return False
        if elapsed + POLL_SECONDS / 60 > max_min:
            print(f"no new finals in {elapsed:.0f} min; games still going")
            return False
        time.sleep(POLL_SECONDS)
