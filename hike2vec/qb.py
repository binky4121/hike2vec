"""Quarterbacks: who started each game, and how good each passer was before it.

A quarterback's value is his EPA per dropback (passes, sacks and scrambles) above that season's league average,
shrunk toward a below-average prior (most quarterbacks without a track record are backups or rookies). Past seasons
count less: last season at 60 percent, the one before at 36 percent. The starter is the passer with the most
dropbacks in the game; before a game that hasn't happened, he comes from the latest starter and the injury report.

The game models get ``qb_delta``: the starter's value minus the average value of the team's recent starters, in
EPA per dropback. A team's ratings are built from games its usual quarterback played, so the delta is what
changes when someone else takes the snaps.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd

from .epa import offense_plays

DECAY = 0.6
K_SHRINK = 250.0       # dropbacks of prior weight
PRIOR = -0.08          # EPA per dropback vs league average for an unknown quarterback
BASELINE_GAMES = 8
BASE_DECAY = 0.8


def qb_games(plays: pd.DataFrame, games: pd.DataFrame) -> pd.DataFrame:
    """One row per passer per game: dropbacks and EPA relative to the season's league average per dropback."""
    o = offense_plays(plays)
    d = o[(o["kind"] == "pass") & o["passer_id"].notna()]
    lg = d.groupby("season")["epa"].mean()
    q = d.groupby(["season", "event_id", "off", "passer_id"]).agg(db=("epa", "size"), epa=("epa", "sum"),
                                                                 name=("passer", "first")).reset_index()
    q["epa_rel"] = q["epa"] - q["db"] * q["season"].map(lg)
    q = q.merge(games[["event_id", "date"]], on="event_id")
    return q.sort_values(["date", "event_id"]).reset_index(drop=True)


class QBBook:
    """Running per-season totals for every passer, so a value can be read at any point in time."""

    def __init__(self):
        self.tot: dict[str, dict[int, list[float]]] = defaultdict(dict)

    def add(self, pid: str, season: int, db: float, epa_rel: float):
        t = self.tot[pid].setdefault(season, [0.0, 0.0])
        t[0] += db
        t[1] += epa_rel

    def value(self, pid: str | None, season: int) -> tuple[float, float]:
        """(shrunk EPA/dropback vs average, effective dropbacks)"""
        if pid is None or pid not in self.tot:
            return PRIOR, 0.0
        n = e = 0.0
        for s, (db, ep) in self.tot[pid].items():
            if s > season:
                continue
            w = DECAY ** (season - s)
            n += w * db
            e += w * ep
        return (e + K_SHRINK * PRIOR) / (n + K_SHRINK), n


def pregame(qg: pd.DataFrame, games: pd.DataFrame) -> tuple[pd.DataFrame, QBBook, dict]:
    """For every team-game: the starter, his pre-game value, the recent-starter baseline and qb_delta.
    Also returns the book (values as of now) and each team's recent starter history."""
    book = QBBook()
    starters = qg.sort_values("db", ascending=False).drop_duplicates(["event_id", "off"])
    st = {(r.event_id, r.off): r.passer_id for r in starters.itertuples()}
    by_game = {k: v for k, v in qg.groupby("event_id")}
    hist: dict[str, list[tuple[int, str]]] = defaultdict(list)   # team -> [(season, starter)]
    rows = []
    g = games[games["home_pts"].notna()].sort_values("date")
    for r in g.itertuples():
        for team in (r.home_id, r.away_id):
            pid = st.get((r.event_id, team))
            v, n = book.value(pid, r.season)
            h = hist[team][-BASELINE_GAMES:]
            if h:
                w = np.array([BASE_DECAY ** (len(h) - 1 - i) for i in range(len(h))])
                vals = np.array([book.value(p, r.season)[0] for _, p in h])
                base = float((w * vals).sum() / w.sum())
            else:
                base = v
            rows.append({"event_id": r.event_id, "team": team, "qb_id": pid, "qb_val": v, "qb_n": n,
                         "qb_base": base, "qb_delta": v - base if pid else 0.0})
        for x in by_game.get(r.event_id, pd.DataFrame()).itertuples():
            book.add(x.passer_id, r.season, x.db, x.epa_rel)
        for team in (r.home_id, r.away_id):
            pid = st.get((r.event_id, team))
            if pid:
                hist[team].append((r.season, pid))
    return pd.DataFrame(rows), book, hist


def baseline_now(book: QBBook, hist: dict, team: str, season: int) -> float:
    h = hist.get(team, [])[-BASELINE_GAMES:]
    if not h:
        return PRIOR
    w = np.array([BASE_DECAY ** (len(h) - 1 - i) for i in range(len(h))])
    vals = np.array([book.value(p, season)[0] for _, p in h])
    return float((w * vals).sum() / w.sum())
