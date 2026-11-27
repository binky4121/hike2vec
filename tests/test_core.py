"""Core checks: play parsing, scoring cleanup, EPA, quarterback values, the game models' symmetry, and seeding."""
import numpy as np
import pandas as pd

from hike2vec import epa, parse, playoffs, qb
from hike2vec.model import Linear, lin_X


def test_name_matching():
    R = parse.Roster()
    R.add("Amon-Ra St. Brown", "1")
    R.add("Jaxon Smith-Njigba", "2")
    R.add("Marvin Harrison Jr.", "3")
    R.add("Aaron Rodgers", "4")
    R.add("Aaron Jones", "5")
    assert R.find("A.St. Brown") == "1"
    assert R.find("J.Smith-Njigba") == "2"
    assert R.find("M.Harrison") == "3"
    assert R.find("Aa.Rodgers") == "4"
    assert R.find_full("Aaron Jones") == "5"


def test_actor_and_target_regex():
    body = parse.LEAD.sub("", "(15:00) (Shotgun) P.Mahomes pass short right to T.Kelce to KC 34 for 9 yards (F.Warner).")
    assert parse.RE_ACTOR.match(body).group(1) == "P.Mahomes"
    assert parse.RE_TARGET.search(body).group(1) == "T.Kelce"
    assert parse.RE_DEPTH.search(body).group(1) == "short"


def _game(rows):
    p = pd.DataFrame(rows)
    p["event_id"] = "g1"
    p["i"] = range(len(p))
    for c, v in (("text", ""), ("type", "5"), ("kind", "rush")):
        if c not in p:
            p[c] = v
    games = pd.DataFrame({"event_id": ["g1"], "home_id": ["H"], "away_id": ["A"]})
    return epa.prepare(p, games)


def test_score_blips_are_cleaned_and_touchdowns_count_seven():
    # a field goal flashes up for one play, then disappears; later a touchdown is scored with the try separate
    rows = [dict(q=1, clock=800, off="H", hs=0, as_=0), dict(q=1, clock=760, off="H", hs=3, as_=0),
            dict(q=1, clock=720, off="H", hs=0, as_=0), dict(q=1, clock=700, off="H", hs=6, as_=0, text="X pass to Y, TOUCHDOWN."),
            dict(q=1, clock=700, off="H", hs=7, as_=0, type="61", kind="special", text="Z extra point is GOOD")]
    for r in rows:
        r["as"] = r.pop("as_")
    p = _game(rows)
    assert list(p["pts_off"]) == [0, 0, 0, 7, 0]
    assert list(p["next_score"][:4]) == [7, 7, 7, 7]


def test_epa_flips_on_change_of_possession():
    class Flat:  # EP = 1 everywhere
        def predict(self, X):
            return np.ones(len(X))
    rows = [dict(q=1, clock=800, off="H", down=1, togo=10, yl100=75, hs=0, **{"as": 0}),
            dict(q=1, clock=780, off="A", down=1, togo=10, yl100=60, hs=0, **{"as": 0})]
    p = epa.add_epa(_game(rows), Flat())
    assert p["epa"].iloc[0] == -2.0       # from +1 for us to +1 for them


def test_qb_shrinkage_and_decay():
    b = qb.QBBook()
    assert b.value("nobody", 2026)[0] == qb.PRIOR
    b.add("x", 2025, 500, 50.0)          # +0.10 per dropback last season
    v, n = b.value("x", 2026)
    assert n == 500 * qb.DECAY
    assert qb.PRIOR < v < 0.10


def test_linear_model_is_antisymmetric():
    rng = np.random.default_rng(0)
    n = 300
    cols = {}
    for side in "ab":
        for c in ["pts_o", "pts_d", "epa_o", "epa_d", "p_pts_o", "p_pts_d", "p_epa_o", "p_epa_d", "elo", "kal",
                  "qb_val", "qb_delta", "rest", "travel"]:
            cols[f"{side}_{c}"] = rng.normal(size=n)
        cols[f"{side}_gp"] = rng.integers(0, 17, n).astype(float)
    t = pd.DataFrame(cols)
    t["home"] = 0.0
    t["playoff"] = 0.0
    t["margin"] = 3 * (t["a_pts_o"] - t["b_pts_o"]) + rng.normal(size=n)
    m = Linear().fit(t)
    swap = t.rename(columns={c: ("b" + c[1:] if c.startswith("a_") else "a" + c[1:]) for c in t.columns if c[:2] in ("a_", "b_")})
    assert np.allclose(m.predict(t), -m.predict(swap))
    assert lin_X(t).shape[1] == 16


def test_seeding_and_head_to_head():
    R = playoffs.Record()
    I = playoffs.IDX
    # Bills and Dolphins tie at 1-1 in the AFC East; the Bills won the head-to-head game
    R.add(I["2"], I["15"], 1.0)          # Bills beat Dolphins
    R.add(I["15"], I["17"], 1.0)         # Dolphins beat Patriots
    R.add(I["20"], I["2"], 1.0)          # Jets beat Bills
    order = playoffs.rank([I[t] for t in playoffs.DIVISIONS["AFC East"]], R, np.random.default_rng(0), True)
    assert order.index(I["2"]) < order.index(I["15"])
    seeds = playoffs.seed(R, np.random.default_rng(0), 7)
    assert len(seeds["AFC"]) == 7 and len(seeds["NFC"]) == 7
    assert len(set(seeds["AFC"]) | set(seeds["NFC"])) == 14


def test_live_activity_and_new_finals(monkeypatch):
    import datetime as dt
    from hike2vec import live
    now = dt.datetime(2026, 11, 29, 18, 0, tzinfo=dt.timezone.utc)
    ev = [{"id": "1", "state": "post", "completed": True, "kickoff": now - dt.timedelta(hours=4), "name": "A@B"},
          {"id": "2", "state": "pre", "completed": False, "kickoff": now + dt.timedelta(minutes=90), "name": "C@D"}]
    assert not live.is_active(ev, 60, now)
    assert live.is_active(ev, 120, now)
    assert live.is_active([{**ev[1], "state": "in"}], 0, now)
    monkeypatch.setattr(live, "finals_on_site", lambda: {"1"})
    assert live.new_finals(ev) == []
    monkeypatch.setattr(live, "finals_on_site", lambda: set())
    assert [e["id"] for e in live.new_finals(ev)] == ["1"]
