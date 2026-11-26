"""Project-wide paths and constants.

One league for now (the NFL). The layout is per league (data/<league>/, artifacts/<league>/, docs/<league>/ ...)
so college football can be added later as a second league next to it.
"""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LEAGUES = ("nfl",)
LEAGUE = os.environ.get("HIKE2VEC_LEAGUE", "nfl")
if LEAGUE not in LEAGUES:
    raise ValueError(f"HIKE2VEC_LEAGUE must be one of {LEAGUES}, not {LEAGUE!r}")
LEAGUE_NAME = {"nfl": "NFL"}[LEAGUE]

DATA = ROOT / "data" / LEAGUE          # local cache (not committed)
RAW = DATA / "raw"
PROC = DATA / "processed"
HIST = ROOT / "history" / LEAGUE       # compact committed copy of completed seasons
ARTIFACTS = ROOT / "artifacts" / LEAGUE  # fitted models, backtests, style model (committed)
OVERRIDES = ROOT / "overrides" / LEAGUE
SITE_ROOT = ROOT / "docs"              # GitHub Pages: chooser page + shared assets
SITE = SITE_ROOT / LEAGUE
SITE_DATA = SITE / "data"

for _p in (RAW, PROC, ARTIFACTS, SITE_DATA, HIST, OVERRIDES):
    _p.mkdir(parents=True, exist_ok=True)

ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"

# ESPN has every NFL game with box scores and down-and-distance play-by-play since 2008 (play text names players
# from about 2009 on). Models train from 2009 so every season has a prior season behind it.
FIRST_SEASON = 2008
FIRST_TRAIN_SEASON = 2009
FIRST_TEST_SEASON = 2012

USER_AGENT = os.environ.get("HIKE2VEC_UA", "hike2vec-research/1.0 (non-commercial research)")
HOST_MIN_INTERVAL: dict[str, float] = {}


def today() -> dt.date:
    override = os.environ.get("HIKE2VEC_TODAY")
    return dt.date.fromisoformat(override) if override else dt.date.today()


def season_for(d: dt.date) -> int:
    """NFL seasons are labelled by the year they start (the 2026 season runs September 2026 to February 2027).
    Until the next season's games begin, the offseason belongs to the season just finished."""
    return d.year if d.month >= 3 else d.year - 1


def current_season() -> int:
    return season_for(today())


def regular_weeks(season: int) -> int:
    return 18 if season >= 2021 else 17


def playoff_seeds(season: int) -> int:
    """Teams per conference that make the playoffs: 6 through 2019, 7 since (only the 1 seed gets a bye)."""
    return 7 if season >= 2020 else 6
