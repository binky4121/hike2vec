"""python -m hike2vec <mode> [--nfl|--cfb]"""
from __future__ import annotations

import os
import sys

MODES = ("daily", "live", "train", "backtest", "all", "publish", "site", "check", "watch", "active")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    for a in list(argv):
        if a.startswith("--") and a[2:] in ("nfl", "cfb"):
            os.environ["HIKE2VEC_LEAGUE"] = a[2:]
            os.environ["HIKE2VEC_LIVE_LEAGUES"] = a[2:]     # check / watch / active: just this league
            argv.remove(a)
    mode = argv[0] if argv else "daily"
    if mode not in MODES:
        sys.exit(f"usage: python -m hike2vec [{'|'.join(MODES)}] [--nfl|--cfb]")
    if mode == "site":
        from . import site
        site.write()
        return
    if mode in ("check", "watch", "active"):
        from . import live
        arg = float(argv[1]) if len(argv) > 1 else None
        ok = live.check() if mode == "check" else live.watch(arg or 45) if mode == "watch" else live.active(arg or 120)
        sys.exit(0 if ok else 1)
    from . import pipeline
    pipeline.run(mode)


if __name__ == "__main__":
    main()
