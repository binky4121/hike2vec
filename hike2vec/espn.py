"""ESPN's public NFL API: the schedule (scoreboard by week) and one compact summary per finished game.

A game summary from ESPN is about 0.5 MB, mostly news, video and logos. Only what the models use is kept on disk
(gzip JSON, about 20 KB a game): teams and score, venue, the box score, every play with its down, distance and field
position, the closing line from pickcenter, and the injury report.
"""
from __future__ import annotations

import datetime as dt
from concurrent.futures import ThreadPoolExecutor

from .config import ESPN_BASE, RAW, current_season, regular_weeks
from .http import cached_json, get_json, read_gz, write_gz

# postseason week numbers on ESPN: 1 wild card, 2 divisional, 3 conference championships, 4 Pro Bowl, 5 Super Bowl
POST_ROUND = {1: "Wild Card", 2: "Divisional", 3: "Conference", 5: "Super Bowl"}


def _week_url(season: int, stype: int, week: int) -> str:
    return f"{ESPN_BASE}/scoreboard?dates={season}&seasontype={stype}&week={week}&limit=100"


def _event_row(e: dict, season: int, stype: int, week: int) -> dict | None:
    c = e["competitions"][0]
    comp = {x["homeAway"]: x for x in c["competitors"]}
    if "home" not in comp or "away" not in comp:
        return None
    h, a = comp["home"], comp["away"]
    st = c.get("status", e.get("status", {})).get("type", {})
    v = c.get("venue") or {}
    addr = v.get("address") or {}

    def sc(x):
        try:
            return int(float(x.get("score")))
        except (TypeError, ValueError):
            return None
    line = {"home_line": None, "total_line": None, "line_provider": None}
    for od in c.get("odds") or []:
        sp, det = od.get("spread"), od.get("details")
        if sp is None and not det:
            continue
        try:
            if det and det.upper() not in ("EVEN", "PK", "OFF"):
                fav, pts = det.split()[0], abs(float(det.split()[-1]))
                sp = -pts if fav == h["team"].get("abbreviation") else pts if fav == a["team"].get("abbreviation") else sp
            elif det:
                sp = 0.0
        except (ValueError, IndexError):
            pass
        line = {"home_line": sp, "total_line": od.get("overUnder"), "line_provider": (od.get("provider") or {}).get("name")}
        break
    return {**line, "event_id": str(e["id"]), "season": season, "stype": stype, "week": week,
            "date": e.get("date"), "status": st.get("name"), "completed": bool(st.get("completed")),
            "home_id": str(h["team"]["id"]), "away_id": str(a["team"]["id"]),
            "home_abbr": h["team"].get("abbreviation"), "away_abbr": a["team"].get("abbreviation"),
            "home_pts": sc(h), "away_pts": sc(a), "neutral": bool(c.get("neutralSite")),
            "venue": v.get("fullName"), "city": addr.get("city"), "state": addr.get("state"),
            "country": addr.get("country"), "indoor": v.get("indoor")}


def schedule(season: int, refresh: bool | None = None) -> list[dict]:
    """Every regular-season and postseason game of a season (preseason and the Pro Bowl skipped)."""
    if refresh is None:
        refresh = season >= current_season()
    weeks = [(2, w) for w in range(1, regular_weeks(season) + 1)] + [(3, w) for w in (1, 2, 3, 5)]

    def one(sw):
        stype, week = sw
        path = RAW / "scoreboard" / str(season) / f"{stype}-{week:02d}.json.gz"
        try:
            d = cached_json(_week_url(season, stype, week), path, refresh=refresh)
        except Exception as e:
            print(f"  scoreboard {season} {stype}/{week}: {e}")
            return []
        return [r for r in (_event_row(e, season, stype, week) for e in d.get("events", [])) if r]
    with ThreadPoolExecutor(6) as ex:
        rows = [r for rs in ex.map(one, weeks) for r in rs]
    seen, out = set(), []
    for r in rows:
        if r["event_id"] not in seen:
            seen.add(r["event_id"])
            out.append(r)
    return out


# ------------------------------------------------------------------ compact summaries
def _compact(js: dict) -> dict:
    hdr = js.get("header", {})
    comp = (hdr.get("competitions") or [{}])[0]
    teams = []
    for x in comp.get("competitors", []):
        t = x.get("team", {})
        logos = t.get("logos") or []
        teams.append({"id": str(t.get("id")), "homeAway": x.get("homeAway"), "abbr": t.get("abbreviation"),
                      "name": t.get("displayName"), "nickname": t.get("name") or t.get("nickname"),
                      "location": t.get("location"), "color": t.get("color"), "alt": t.get("alternateColor"),
                      "logo": logos[0]["href"] if logos else None, "score": x.get("score"),
                      "linescores": [ls.get("displayValue") for ls in x.get("linescores", [])]})
    box = js.get("boxscore", {})
    bteams = [{"id": str(t["team"]["id"]),
               "stats": {s["name"]: s.get("displayValue") for s in t.get("statistics", [])}} for t in box.get("teams", [])]
    bplayers = []
    for t in box.get("players", []):
        for cat in t.get("statistics", []):
            bplayers.append({"team": str(t["team"]["id"]), "cat": cat.get("name"), "keys": cat.get("keys") or cat.get("labels"),
                             "athletes": [{"id": str(a["athlete"].get("id")), "name": a["athlete"].get("displayName"),
                                           "short": a["athlete"].get("shortName"), "jersey": a["athlete"].get("jersey"),
                                           "stats": a.get("stats")} for a in cat.get("athletes", [])]})
    plays = []
    for di, drv in enumerate((js.get("drives") or {}).get("previous", []) or []):
        dteam = str((drv.get("team") or {}).get("id"))
        for p in drv.get("plays", []):
            s, e = p.get("start") or {}, p.get("end") or {}
            plays.append({"d": di, "dt": dteam, "dr": drv.get("result") or drv.get("displayResult"),
                          "seq": p.get("sequenceNumber"), "type": (p.get("type") or {}).get("id"),
                          "ttext": (p.get("type") or {}).get("text"), "text": p.get("text"),
                          "q": (p.get("period") or {}).get("number"), "clk": (p.get("clock") or {}).get("displayValue"),
                          "hs": p.get("homeScore"), "as": p.get("awayScore"), "score": p.get("scoringPlay"),
                          "sv": p.get("scoreValue"), "yds": p.get("statYardage"), "pen": p.get("isPenalty"),
                          "to": p.get("isTurnover"),
                          "s": [s.get("down"), s.get("distance"), s.get("yardsToEndzone"), str((s.get("team") or {}).get("id"))],
                          "e": [e.get("down"), e.get("distance"), e.get("yardsToEndzone"), str((e.get("team") or {}).get("id"))]})
    line = {}
    for pc in js.get("pickcenter") or []:
        sp, ou = pc.get("spread"), pc.get("overUnder")
        if sp is None and ou is None:
            continue
        line = {"provider": (pc.get("provider") or {}).get("name"), "spread": sp, "total": ou,
                "details": pc.get("details"),
                "home_ml": (pc.get("homeTeamOdds") or {}).get("moneyLine"),
                "away_ml": (pc.get("awayTeamOdds") or {}).get("moneyLine")}
        break
    gi = js.get("gameInfo", {})
    v = gi.get("venue", {})
    inj = []
    for t in js.get("injuries") or []:
        for i in t.get("injuries", []):
            a = i.get("athlete") or {}
            inj.append({"team": str((t.get("team") or {}).get("id")), "id": str(a.get("id")), "name": a.get("displayName"),
                        "pos": (a.get("position") or {}).get("abbreviation"), "status": i.get("status")})
    return {"id": str(hdr.get("id") or comp.get("id")), "date": comp.get("date"), "neutral": comp.get("neutralSite"),
            "season": (hdr.get("season") or {}).get("year"), "stype": (hdr.get("season") or {}).get("type"),
            "week": hdr.get("week"), "teams": teams, "box_teams": bteams, "box_players": bplayers, "plays": plays,
            "line": line, "venue": {"name": v.get("fullName"), "city": (v.get("address") or {}).get("city"),
                                    "state": (v.get("address") or {}).get("state"), "grass": v.get("grass")},
            "weather": gi.get("weather"), "attendance": gi.get("attendance"), "injuries": inj}


def summary_path(season: int, event_id: str):
    return RAW / "summaries" / str(season) / f"{event_id}.json.gz"


def summary(season: int, event_id: str, refresh: bool = False) -> dict:
    p = summary_path(season, event_id)
    if p.exists() and not refresh:
        return read_gz(p)
    js = get_json(f"{ESPN_BASE}/summary?event={event_id}")
    c = _compact(js)
    write_gz(p, c)
    return c


def fetch_summaries(events: list[dict], workers: int = 6) -> int:
    """Download the compact summary of every finished game not yet on disk, and again for games that ended in the
    last 36 hours (stat corrections). Returns how many were fetched."""
    now = now_utc()

    def recent(e):
        try:
            kick = dt.datetime.fromisoformat(str(e["date"]).replace("Z", "+00:00"))
        except ValueError:
            return False
        return now - kick < dt.timedelta(hours=36)
    todo = [e for e in events if e["completed"] and (not summary_path(e["season"], e["event_id"]).exists() or recent(e))]
    if not todo:
        return 0

    def one(e):
        try:
            summary(e["season"], e["event_id"], refresh=True)
            return 1
        except Exception as ex:
            print(f"  summary {e['event_id']}: {ex}")
            return 0
    with ThreadPoolExecutor(workers) as ex:
        n = sum(ex.map(one, todo))
    return n


def injuries() -> list[dict]:
    """ESPN's current league-wide injury report (status per player: Out, Doubtful, Questionable, IR...)."""
    try:
        d = get_json(f"{ESPN_BASE}/injuries")
    except Exception as e:
        print(f"  injuries: {e}")
        return []
    out = []
    for t in d.get("injuries", []):
        tid = str(t.get("id"))
        for i in t.get("injuries", []):
            a = i.get("athlete") or {}
            out.append({"team_id": tid, "id": str(((a.get("links") or [{}])[0].get("href") or "").split("/id/")[-1].split("/")[0])
                        if not a.get("id") else str(a.get("id")),
                        "name": a.get("displayName"), "pos": (a.get("position") or {}).get("abbreviation"),
                        "status": i.get("status"), "detail": i.get("shortComment") or i.get("longComment"),
                        "date": i.get("date")})
    return out


def depth_qbs(team_ids: list[str], season: int) -> dict[str, list[dict]]:
    """Each team's quarterbacks in depth-chart order (the starter first), from ESPN's depth chart."""
    def one(tid):
        try:
            d = get_json(f"https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/{season}/teams/{tid}/depthcharts")
        except Exception:
            return tid, None
        for chart in d.get("items", []):
            pos = (chart.get("positions") or {}).get("qb")
            if not pos:
                continue
            ath = []
            for a in sorted(pos.get("athletes", []), key=lambda x: x.get("rank", 99)):
                ref = (a.get("athlete") or {}).get("$ref", "")
                aid = ref.split("/athletes/")[-1].split("?")[0] if "/athletes/" in ref else None
                if aid:
                    ath.append({"id": aid, "rank": a.get("rank")})
            if ath:
                return tid, ath
        return tid, None
    with ThreadPoolExecutor(6) as ex:
        return {t: a for t, a in ex.map(one, team_ids) if a}


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def rosters(team_ids: list[str]) -> list[dict]:
    """Current rosters: every player's position, jersey, age, experience, size, college and status."""
    out = []

    def one(tid):
        try:
            d = get_json(f"{ESPN_BASE}/teams/{tid}/roster")
        except Exception as e:
            print(f"  roster {tid}: {e}")
            return []
        rows = []
        for grp in d.get("athletes", []):
            for a in grp.get("items", []):
                rows.append({"team_id": str(tid), "id": str(a.get("id")), "name": a.get("displayName"),
                             "pos": (a.get("position") or {}).get("abbreviation"), "unit": grp.get("position"),
                             "jersey": a.get("jersey"), "age": a.get("age"),
                             "exp": (a.get("experience") or {}).get("years"), "height": a.get("displayHeight"),
                             "weight": a.get("displayWeight"), "college": (a.get("college") or {}).get("name"),
                             "headshot": (a.get("headshot") or {}).get("href"),
                             "status": (a.get("status") or {}).get("name")})
        return rows
    with ThreadPoolExecutor(6) as ex:
        for rows in ex.map(one, team_ids):
            out.extend(rows)
    return out
