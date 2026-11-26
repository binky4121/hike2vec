"""Playoff odds: the rest of the regular season played out many times, then the NFL bracket.

* Every remaining game is priced by the game model at its real site. Each simulated season also moves every team's
  strength by a random amount (the rating's own uncertainty, from the Kalman filter), so a team that's overrated
  is overrated in all of its games at once. The game-level spread shrinks to match, so totals stay calibrated.
* Seeding: four division winners by record, then the best non-winners (three wild cards since 2020, two before).
  Ties go to head-to-head among the tied teams, then division record (within a division) or conference record,
  then a coin flip. The official rules have more steps (common games, strength of victory) that rarely matter.
  Once the regular season is over, ESPN's official seeds are used.
* Bracket: since 2020 only the 1 seed gets a bye (2 v 7, 3 v 6, 4 v 5); before, the top two did. The top
  remaining seed plays the lowest one in the divisional round; the higher seed hosts every game until the Super
  Bowl, which is neutral. Games already played are locked in.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ESPN team id -> (conference, division)
DIVISIONS = {
    "AFC East": ["2", "15", "17", "20"], "AFC North": ["33", "4", "5", "23"],
    "AFC South": ["34", "11", "30", "10"], "AFC West": ["7", "12", "13", "24"],
    "NFC East": ["6", "19", "21", "28"], "NFC North": ["3", "8", "9", "16"],
    "NFC South": ["1", "29", "18", "27"], "NFC West": ["22", "14", "25", "26"],
}
CONF = {t: d.split()[0] for d, ts in DIVISIONS.items() for t in ts}
DIV = {t: d for d, ts in DIVISIONS.items() for t in ts}
TEAMS = sorted(CONF)
IDX = {t: i for i, t in enumerate(TEAMS)}
N = len(TEAMS)


class Record:
    """Win/loss/tie counts overall, in division, in conference, and head to head (ties count half)."""

    def __init__(self):
        self.w = np.zeros(N)
        self.g = np.zeros(N)
        self.dw = np.zeros(N)
        self.dg = np.zeros(N)
        self.cw = np.zeros(N)
        self.cg = np.zeros(N)
        self.h2h = np.zeros((N, N))
        self.hg = np.zeros((N, N))

    def add(self, h: int, a: int, res: float):
        """res = 1 home win, 0 away win, 0.5 tie"""
        th, ta = TEAMS[h], TEAMS[a]
        self.w[h] += res
        self.w[a] += 1 - res
        self.g[h] += 1
        self.g[a] += 1
        if DIV[th] == DIV[ta]:
            self.dw[h] += res
            self.dw[a] += 1 - res
            self.dg[h] += 1
            self.dg[a] += 1
        if CONF[th] == CONF[ta]:
            self.cw[h] += res
            self.cw[a] += 1 - res
            self.cg[h] += 1
            self.cg[a] += 1
        self.h2h[h, a] += res
        self.h2h[a, h] += 1 - res
        self.hg[h, a] += 1
        self.hg[a, h] += 1

    def copy(self):
        r = Record()
        for k in ("w", "g", "dw", "dg", "cw", "cg", "h2h", "hg"):
            setattr(r, k, getattr(self, k).copy())
        return r


def _pct(w, g):
    return np.where(g > 0, w / np.maximum(g, 1), 0.5)


def rank(team_idx: list[int], R: Record, rng, same_div: bool) -> list[int]:
    """Order teams best first: win pct, then head-to-head among the tied, then division or conference pct, then
    a coin flip."""
    wp = _pct(R.w, R.g)
    out = []
    groups: dict[float, list[int]] = {}
    for i in team_idx:
        groups.setdefault(round(float(wp[i]), 6), []).append(i)
    for key in sorted(groups, reverse=True):
        grp = groups[key]
        if len(grp) == 1:
            out += grp
            continue
        sub = np.array(grp)
        hw = R.h2h[np.ix_(sub, sub)].sum(1)
        hg = R.hg[np.ix_(sub, sub)].sum(1)
        h = _pct(hw, hg)
        sec = _pct(R.dw[sub], R.dg[sub]) if same_div else _pct(R.cw[sub], R.cg[sub])
        coin = rng.random(len(sub))
        order = np.lexsort((coin, -sec, -h))
        out += [int(sub[o]) for o in order]
    return out


def seed(R: Record, rng, n_seeds: int) -> dict[str, list[int]]:
    """Conference -> team indices in seed order (1..n_seeds)."""
    out = {}
    for conf in ("AFC", "NFC"):
        winners, rest = [], []
        for d, ts in DIVISIONS.items():
            if not d.startswith(conf):
                continue
            o = rank([IDX[t] for t in ts], R, rng, same_div=True)
            winners.append(o[0])
            rest += o[1:]
        out[conf] = rank(winners, R, rng, False) + rank(rest, R, rng, False)[: n_seeds - 4]
    return out


def bracket_odds(seeds: dict[str, list[int]], win_p, n_seeds: int, rng, played: dict | None = None):
    """Play one bracket. win_p(i, j, neutral) -> P(i beats j) with i hosting unless neutral. ``played`` maps
    frozenset({i, j}) -> winner for games already played. Returns reached[round] sets and the champion."""
    played = played or {}

    def game(i, j, neutral=False):
        k = frozenset((i, j))
        if k in played:
            return played[k]
        return i if rng.random() < win_p(i, j, neutral) else j
    reached = {"div": set(), "conf": set(), "sb": set()}
    champs = {}
    for conf, s in seeds.items():
        byes = 1 if n_seeds == 7 else 2
        alive = list(s[:byes])
        pairs = [(byes + k, n_seeds - 1 - k) for k in range((n_seeds - byes) // 2)]
        for a, b in pairs:
            alive.append(game(s[a], s[b]))
        order = {t: r for r, t in enumerate(s)}
        alive.sort(key=lambda t: order[t])
        reached["div"].update(alive)
        if len(alive) == 4:
            w1 = game(alive[0], alive[3])
            w2 = game(alive[1], alive[2])
        else:
            w1, w2 = alive[0], alive[1]
        two = sorted([w1, w2], key=lambda t: order[t])
        reached["conf"].update(two)
        champs[conf] = game(two[0], two[1])
        reached["sb"].add(champs[conf])
    a, n = champs["AFC"], champs["NFC"]
    winner = game(a, n, neutral=True)
    return reached, winner


def simulate(done: pd.DataFrame, remaining: pd.DataFrame, margin_fn, sigma: float, tau: dict[str, float],
             season: int, n_sims: int = 10000, official_seeds: dict | None = None, played_post: dict | None = None,
             seed_rng: int = 7) -> dict:
    """done / remaining: regular-season games (home_id, away_id, margin for done). margin_fn(home, away, neutral,
    playoff) -> expected home margin. tau: per-team strength uncertainty (points)."""
    from .config import playoff_seeds
    n_seeds = playoff_seeds(season)
    rng = np.random.default_rng(seed_rng)
    base = Record()
    for r in done.itertuples():
        if r.home_id in IDX and r.away_id in IDX:
            res = 1.0 if r.margin > 0 else 0.0 if r.margin < 0 else 0.5
            base.add(IDX[r.home_id], IDX[r.away_id], res)
    rem = [(IDX[r.home_id], IDX[r.away_id], bool(r.neutral)) for r in remaining.itertuples()
           if r.home_id in IDX and r.away_id in IDX]
    m_rem = np.array([margin_fn(TEAMS[h], TEAMS[a], n, False) for h, a, n in rem])
    # playoff matrices: P(i beats j) with i hosting / at a neutral site
    MH = np.zeros((N, N))
    MN = np.zeros((N, N))
    for i in range(N):
        for j in range(N):
            if i != j:
                MH[i, j] = margin_fn(TEAMS[i], TEAMS[j], False, True)
                MN[i, j] = margin_fn(TEAMS[i], TEAMS[j], True, True)
    tau_v = np.array([tau.get(t, 3.0) for t in TEAMS])
    from scipy.stats import norm
    wins = np.zeros((n_sims, N))
    cnt = {k: np.zeros(N) for k in ("playoffs", "div", "bye", "r_div", "r_conf", "r_sb", "champ")}
    seed_ct = np.zeros((N, n_seeds))
    hi, ai = (np.array([x[0] for x in rem], int), np.array([x[1] for x in rem], int)) if rem else (np.zeros(0, int),) * 2
    for s in range(n_sims):
        z = rng.normal(0, 1, N) * tau_v
        R = base.copy()
        if len(rem):
            sg = np.sqrt(np.maximum(sigma ** 2 - tau_v[hi] ** 2 - tau_v[ai] ** 2, 25))
            p = norm.cdf((m_rem + z[hi] - z[ai]) / sg)
            res = (rng.random(len(rem)) < p).astype(float)
            for (h, a, _), x in zip(rem, res):
                R.add(h, a, x)
        wins[s] = R.w
        sd = official_seeds if official_seeds else seed(R, rng, n_seeds)
        for conf, lst in sd.items():
            for k, t in enumerate(lst):
                seed_ct[t, k] += 1
                cnt["playoffs"][t] += 1
                if k < 4:
                    cnt["div"][t] += 1
                if k < (1 if n_seeds == 7 else 2):
                    cnt["bye"][t] += 1
        sgp = np.sqrt(max(sigma ** 2 - 2 * 9.0, 25))

        def win_p(i, j, neutral, z=z, sgp=sgp):
            m = (MN if neutral else MH)[i, j] + z[i] - z[j]
            return float(norm.cdf(m / sgp))
        reached, champ = bracket_odds(sd, win_p, n_seeds, rng, played_post)
        for k, key in (("div", "r_div"), ("conf", "r_conf"), ("sb", "r_sb")):
            for t in reached[k]:
                cnt[key][t] += 1
        cnt["champ"][champ] += 1
    out = {"n_sims": n_sims, "n_seeds": n_seeds, "teams": []}
    for t in TEAMS:
        i = IDX[t]
        w = wins[:, i]
        out["teams"].append({"id": t, "conf": CONF[t], "div": DIV[t], "w": float(base.w[i]), "g": float(base.g[i]),
                             "proj_w": float(w.mean()), "w_lo": float(np.quantile(w, 0.1)), "w_hi": float(np.quantile(w, 0.9)),
                             **{f"p_{k}": float(v[i] / n_sims) for k, v in cnt.items()},
                             "seeds": (seed_ct[i] / n_sims).round(4).tolist()})
    out["standings_seeds"] = {c: [TEAMS[i] for i in lst] for c, lst in seed(base, np.random.default_rng(1), n_seeds).items()}
    out["records"] = {TEAMS[i]: {"w": float(base.w[i]), "g": float(base.g[i]), "dw": float(base.dw[i]), "dg": float(base.dg[i]),
                                 "cw": float(base.cw[i]), "cg": float(base.cg[i])} for i in range(N)}
    return out
