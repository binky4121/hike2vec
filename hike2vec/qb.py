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

import re
from collections import defaultdict

import numpy as np
import pandas as pd

from .epa import offense_plays

DECAY = 0.6
from .config import COLLEGE, ROOT

K_SHRINK = 250.0       # dropbacks of prior weight
# EPA per dropback vs league average for a quarterback without a track record. NFL: set by where he was drafted
# (ESPN's draft records on the college side, 2009 on): first round -0.10, rounds two and three -0.20, anyone else
# (later picks, undrafted, unknown) -0.30. Backups really are that much worse, and in the backtest these priors beat
# the old flat -0.08 by 0.004 log loss. College: the flat -0.08.
PRIOR = -0.08 if COLLEGE else -0.30
DRAFT_PRIOR = ((32, -0.10), (100, -0.20))


def draft_priors() -> dict[str, float]:
    """NFL athlete id -> prior, from the drafts and college bios committed under history/cfb/."""
    if COLLEGE:
        return {}
    import glob
    files = glob.glob(str(ROOT / "history" / "cfb" / "draft" / "*.parquet"))
    if not files:
        return {}
    d = pd.concat([pd.read_parquet(f) for f in files])
    d = d[d["overall"].notna()]
    bios = ROOT / "history" / "cfb" / "bios.parquet"
    pro = {}
    if bios.exists():
        b = pd.read_parquet(bios)
        if "pro_id" in b:
            pro = b.dropna(subset=["pro_id"]).set_index("athlete_id")["pro_id"].to_dict()
    nid = d["nfl_id"].fillna(d["athlete_id"].map(pro)).fillna(d["athlete_id"]) if "nfl_id" in d else d["athlete_id"]
    out = {}
    for i, pk in zip(nid, d["overall"]):
        out[str(i)] = next((v for k, v in DRAFT_PRIOR if pk <= k), PRIOR)
    return out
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

    def __init__(self, priors: dict | None = None):
        self.tot: dict[str, dict[int, list[float]]] = defaultdict(dict)
        self.priors = priors or {}

    def prior(self, pid) -> float:
        return self.priors.get(pid, PRIOR)

    def add(self, pid: str, season: int, db: float, epa_rel: float):
        t = self.tot[pid].setdefault(season, [0.0, 0.0])
        t[0] += db
        t[1] += epa_rel

    def value(self, pid: str | None, season: int) -> tuple[float, float]:
        """(shrunk EPA/dropback vs average, effective dropbacks)"""
        prior = self.prior(pid)
        if pid is None or pid not in self.tot:
            return prior, 0.0
        n = e = 0.0
        for s, (db, ep) in self.tot[pid].items():
            if s > season:
                continue
            w = DECAY ** (season - s)
            n += w * db
            e += w * ep
        return (e + K_SHRINK * prior) / (n + K_SHRINK), n


def pregame(qg: pd.DataFrame, games: pd.DataFrame, priors: dict | None = None) -> tuple[pd.DataFrame, QBBook, dict]:
    """For every team-game: the starter, his pre-game value, the recent-starter baseline and qb_delta.
    Also returns the book (values as of now) and each team's recent starter history."""
    book = QBBook(priors)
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


# ------------------------------------------------------------------ injured starters coming back
# A team's regular starter: at least REG_MIN of its last REG_GAMES starts, including the latest one before he went out.
REG_GAMES, REG_MIN = 8, 5
# Return times are measured on above-average regulars only. Below-average regulars who lose the job often never get it
# back that season (they were benched), and a player on the injury report wasn't benched.
RETURN_MIN_VAL = 0.0
RETURN_TAIL = 4         # from this many weeks out on, one pooled weekly return rate (few cases are out that long)
IR_MIN_WEEKS = 4        # injured reserve (and PUP, NFI) means at least four games out
IR_STATUSES = {"Injured Reserve", "Reserve/Injured", "Injured Reserve - Designated For Return",
               "Physically Unable to Perform", "Non Football Injury"}
SEASON_OVER = re.compile(r"season-ending|out for the season|for the (rest|remainder) of the season|"
                         r"miss the (rest|remainder) of the season", re.I)


def absences(qbp: pd.DataFrame, games: pd.DataFrame) -> pd.DataFrame:
    """Every time a regular starter missed a game: how many calendar weeks until he started again that season
    (back=True), or until the team's last game of the season (back=False, still out). qb_val is his value going into
    his last start before the absence."""
    g = games[games["home_pts"].notna()][["event_id", "date", "season"]]
    x = qbp[["event_id", "team", "qb_id", "qb_val"]].merge(g, on="event_id")
    x["date"] = pd.to_datetime(x["date"], utc=True)
    rows = []
    for team, d in x.sort_values("date").groupby("team"):
        ids = [i if isinstance(i, str) else None for i in d["qb_id"]]
        vals, dates, seas = d["qb_val"].tolist(), d["date"].tolist(), d["season"].tolist()
        for i in range(REG_GAMES, len(ids)):
            reg = ids[i - 1]
            if (reg is None or ids[i] is None or ids[i] == reg or seas[i - 1] != seas[i]
                    or ids[i - REG_GAMES:i].count(reg) < REG_MIN):
                continue
            later = [j for j in range(i + 1, len(ids)) if seas[j] == seas[i]]
            j = next((j for j in later if ids[j] == reg), None)
            if j is not None:
                weeks, back = max(1, round((dates[j] - dates[i]).days / 7)), True
            else:
                weeks, back = round((dates[later[-1]] - dates[i]).days / 7) if later else 0, False
            rows.append({"team": team, "season": seas[i], "qb_id": reg, "qb_val": vals[i - 1], "weeks": weeks,
                         "back": back})
    return pd.DataFrame(rows, columns=["team", "season", "qb_id", "qb_val", "weeks", "back"])


def return_curve(ab: pd.DataFrame, weeks: int = 30) -> np.ndarray:
    """P(back by k calendar weeks after the first missed game), k = 0..weeks. Kaplan-Meier on above-average regulars:
    a separate weekly rate for each of the first weeks, then one pooled rate from RETURN_TAIL weeks on."""
    a = ab[ab["qb_val"] > RETURN_MIN_VAL]
    k, back = a["weeks"].to_numpy(int), a["back"].to_numpy(bool)
    h = np.zeros(weeks + 1)
    for w in range(1, RETURN_TAIL):
        risk = (k >= w).sum()
        h[w] = ((k == w) & back).sum() / risk if risk else 0.0
    risk = np.clip(k - RETURN_TAIL + 1, 0, None).sum()          # weeks at risk, RETURN_TAIL weeks out and later
    h[RETURN_TAIL:] = (back & (k >= RETURN_TAIL)).sum() / risk if risk else 0.0
    return 1 - np.cumprod(1 - h)


def p_back(curve: np.ndarray, k_out: int, k: int, ir: bool = False) -> float:
    """P(a regular who first missed a game at week 0, and was still out at week k_out, is back by week k)."""
    def surv(w):
        w = int(min(max(w, 0), len(curve) - 1))
        if ir and w < IR_MIN_WEEKS:
            return 1.0
        s = 1 - float(curve[w])
        return s / (1 - float(curve[IR_MIN_WEEKS - 1])) if ir else s
    if k <= k_out:
        return 0.0
    s0 = surv(k_out)
    return float(1 - surv(k) / s0) if s0 > 0 else 0.0
