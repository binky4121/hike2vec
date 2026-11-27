"""Project-wide paths and constants.

Two leagues: the NFL ("nfl") and Division I college football ("cfb": FBS and FCS). The layout is per league
(data/<league>/, artifacts/<league>/, docs/<league>/ ...). Set HIKE2VEC_LEAGUE or pass --nfl / --cfb to the CLI.
"""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LEAGUES = ("nfl", "cfb")
LEAGUE = os.environ.get("HIKE2VEC_LEAGUE", "nfl")
if LEAGUE not in LEAGUES:
    raise ValueError(f"HIKE2VEC_LEAGUE must be one of {LEAGUES}, not {LEAGUE!r}")
LEAGUE_NAME = {"nfl": "NFL", "cfb": "college football"}[LEAGUE]
COLLEGE = LEAGUE == "cfb"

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

ESPN_SLUG = {"nfl": "nfl", "cfb": "college-football"}[LEAGUE]
ESPN_BASE = f"https://site.api.espn.com/apis/site/v2/sports/football/{ESPN_SLUG}"
# Division I college football on ESPN: group 80 is FBS, group 81 is FCS. Games against teams outside Division I are
# dropped.
CFB_GROUPS = {"80": "FBS", "81": "FCS"}

# ESPN has every NFL game with box scores and down-and-distance play-by-play since 2008 (play text names players
# from about 2009 on), and nearly every FBS game since 2008 (FCS play-by-play fills in over the following seasons).
# Models train from 2009 so every season has a prior season behind it.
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
    """Regular-season weeks. College football's calendar on ESPN runs up to 16 weeks (conference championships and
    Army-Navy at the end); a season with fewer just leaves the last weeks empty."""
    if COLLEGE:
        return 16
    return 18 if season >= 2021 else 17


def cfp_size(season: int) -> int:
    """College Football Playoff field: 12 teams since 2024 (and still in 2026), 4 from 2014 to 2023, and before that
    the BCS title game between the top two."""
    return 12 if season >= 2024 else 4 if season >= 2014 else 2


def playoff_seeds(season: int) -> int:
    """Teams per conference that make the playoffs: 6 through 2019, 7 since (only the 1 seed gets a bye)."""
    return 7 if season >= 2020 else 6
