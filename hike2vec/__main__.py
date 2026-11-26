"""python -m hike2vec <mode> [--nfl]"""
from __future__ import annotations

import os
import sys

MODES = ("daily", "live", "train", "backtest", "all", "publish", "site", "check")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    for a in list(argv):
        if a.startswith("--") and a[2:] in ("nfl",):
            os.environ["HIKE2VEC_LEAGUE"] = a[2:]
            argv.remove(a)
    mode = argv[0] if argv else "daily"
    if mode not in MODES:
        sys.exit(f"usage: python -m hike2vec [{'|'.join(MODES)}] [--nfl]")
    if mode == "site":
        from . import site
        site.write()
        return
    if mode == "check":
        from . import live
        sys.exit(0 if live.check() else 1)
    from . import pipeline
    pipeline.run(mode)


if __name__ == "__main__":
    main()
