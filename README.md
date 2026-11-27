# hike2vec

Power ratings, game forecasts, quarterback and player values, team style identities, and playoff odds for the NFL.
It's the football sibling of [hoop2vec](https://github.com/mkearney/hoop2vec): same design, same approach. Everything
is built from free public data (ESPN), every forecast uses only what was known before kickoff, and the models are
graded on seasons they never saw, with closing betting lines as the yardstick. Ratings update within minutes of each
final and are rebuilt from scratch every morning.

**Site:** GitHub Pages, served from `docs/`. The home page picks a league (just the NFL for now). `docs/nfl/` runs the
app in `docs/assets/` on its own data in `docs/nfl/data/`. The layout is per league, so college football can be added
next to it later.

## What's on the site

* **Ratings:** every team's Power (points better than an average team on a neutral field), adjusted points scored
  and allowed, EPA per play on offense and defense (overall, passing, running, success rate), strength of schedule,
  the expected starting quarterback, and playoff odds.
* **Teams:** Power through the season, schedule with the forecast for every game, skill players, style identity,
  season-by-season history, and the injury report.
* **Players:** EPA value and impact for quarterbacks, running backs, and receivers, box-score lines for defenders and
  kickers, and a career page for every rostered player.
* **Playoffs:** the rest of the season simulated 10,000 times: projected wins, division, seed, and round-by-round odds.
* **Matchup Lab:** any two teams at either stadium or a neutral site, with the live game model running in the
  browser and the margin broken into its parts.
* **Games:** this week's win probabilities and predicted scores next to the betting line, and this season's results
  next to the forecast made before kickoff.
* **Styles and Method:** what each style dimension means, how every model works, and the backtests.

## Expected points

Every play since 2008 gets an expected-points value: the average value of the next score in the same half, from the
offense's view, given down, distance, field position, and time left (`hike2vec/epa.py`, a gradient-boosted model).
EPA is the change across a play. Offense and defense rates count dropbacks (passes, sacks, scrambles) and designed
runs, minus kneel-downs, spikes, and plays wiped out by penalties. Two ESPN quirks are handled on the way:

* The running score has blips in older games (a field goal shown for one play, then gone). Scores never go down, so
  each side's score is cleaned to its suffix minimum, then its running maximum. After cleaning, the final score
  matches the box score in 99.6 to 100 percent of games every season.
* ESPN's own "end of play" state is unreliable before 2022, so the state after a play is the start of the next play
  with a down in the same half.

A team's offensive EPA correlates with its points at about 0.75 per game, in line with the standard public models.

## Ratings and the game model

* **Adjusted ratings** (`ratings.py`): weighted ridge regressions of each team-game's points, EPA per play, pass and
  run EPA, and success rate on the team's offense, the opponent's defense, and home field. Solved before every week
  from that season's games so far, and at the end of each season as the prior for the next.
* **Elo** (K = 20, margin-of-victory multiplier, a third of the way back to average between seasons) and a **Kalman**
  rating that drifts a little each week and a lot between seasons.
* **Quarterbacks** (`qb.py`): EPA per dropback above that season's league average, shrunk toward a below-average prior
  (250 dropbacks of weight), with last season at 60 percent and the one before at 36 percent. The models see the
  starter's value and the gap to the team's recent starters. For games not yet played, the starter is the latest one
  unless ESPN lists him out, then the depth chart.
* **Linear game model:** ridge regression of the home margin on the two teams' differences in net points and net EPA
  (this season and last, each also scaled by games played), Elo, Kalman, quarterbacks, rest, travel, and home field.
* **Matchup network:** a small multilayer perceptron (two hidden layers, five seeds) on both teams' feature vectors.
  Both models are antisymmetric: swap the teams and the forecast flips.
* **Blend:** half and half right now, the weight chosen by the backtest. P(win) = Φ(margin / 12.3).

**Power** is a team's average predicted margin against every other team on a neutral field.

## Backtest

Season-ahead, 2012–2025: for each test season every model is trained only on earlier seasons, then predicts every
game from features as of the week before. The blend weight and σ for each season also come only from earlier
seasons. Log loss, lower is better (a coin flip is 0.693):

| Model | All games (3,829) | Playoffs (166) | Games with a closing line (3,095) |
|---|---|---|---|
| **hike2vec blend** | **0.6231** | 0.6043 | 0.6247 |
| Linear game model | **0.6231** | 0.6043 | 0.6244 |
| Matchup network | 0.6232 | **0.6033** | 0.6250 |
| Kalman rating | 0.6315 | 0.6193 | 0.6311 |
| Elo | 0.6321 | 0.6193 | 0.6322 |
| Adjusted points | 0.6340 | 0.6154 | 0.6344 |
| Closing line (benchmark only) | – | – | **0.6173** |

The linear model beats Elo by 0.009 (95% CI 0.004 to 0.014), and the blend picks the winner 65.2 percent of the time. The network and
the linear model are level, so the blend weight doesn't matter much. The closing line beats everything by about
0.007, as a sharp market should: it sees injuries, weather, and news the model doesn't. Lines come from ESPN's
pickcenter: a consensus line for 2012–2023 and DraftKings for part of 2025. ESPN has none for 2024, and the site now
stores each line it sees before kickoff (`history/nfl/lines.parquet`) so the record fills in from here.

Taking the quarterback out of the linear model costs 0.0094 log loss (95% CI 0.0058 to 0.0132), the biggest single
input after the team ratings.

## Players

EPA is credited the usual public way (`players.py`): dropbacks to the passer, designed runs to the ball carrier,
targets to the receiver. Passers and targets are parsed from ESPN's play text and matched to box-score names
(about 99 percent of passes and runs since 2009; 2008's text has no names). Value is EPA per play above the league
average, shrunk toward a typical backup; Impact is points per game above that backup. Linemen and defenders get
box-score lines only, because public play-by-play doesn't credit them.

## Playoff odds

`playoffs.py` plays the rest of the regular season 10,000 times with the game model. Each simulated season also
shifts every team's strength by a random amount from the Kalman rating's uncertainty, so an overrated team is
overrated in all of its games at once, and the per-game spread shrinks to keep the total calibrated. Seeding follows
the NFL format (three wild cards since 2020, two before). Ties go to head-to-head, then division or conference record,
then a coin flip; the official tiebreakers have more steps that rarely matter, and once the regular season ends the
official seeds are used. The higher seed hosts until the neutral-site Super Bowl, and games already played are locked
in.

## Team styles

`style.py` measures a dozen tendencies per side of the ball for every team-season: pass rate over expected in
neutral situations, deep-pass share, shotgun, no-huddle, pace, edge runs, scrambles, sacks, fourth-and-short
aggressiveness, explosive plays, and success rates, plus what opponents do against each defense. Rates are shrunk by
play count and compared with the league that season. A varimax factor analysis gives three dimensions per side and
k-means gives five archetypes. The names (Aerial machine, Run and launch, Grind it out, Hurry-up, Short and steady;
Run stuffers, No-fly zone, Leaky, Bend don't break, Boom or bust) are written by hand in
`artifacts/nfl/style/style_names.json`.

## Usage

```bash
pip install -r requirements.txt

python -m hike2vec daily      # refresh the season -> EPA, ratings, forecasts, playoff odds, players, styles, site JSON
python -m hike2vec live       # the same, run as games finish
python -m hike2vec train      # + refit expected points and the live game models
python -m hike2vec backtest   # + season-ahead backtest of every model (re-chooses the blend weight and sigma)
python -m hike2vec all        # backtest + publish
python -m hike2vec publish    # re-export from the cached data, no network
python -m hike2vec site       # rewrite the page shells and crawl files
python -m hike2vec check      # exit 0 if ESPN has a final the site doesn't (standard library only)
python -m hike2vec watch 45   # poll while games are on; exit 0 at the first new final
python -m hike2vec active 120 # exit 0 if a game is in progress or kicks off within 120 minutes
```

A fresh data cache downloads every game since 2008 (about 5,000 compact summaries) in two or three minutes; after
that only the current season is fetched. A full refresh takes about a minute. Requests identify themselves
(`hike2vec-research/1.0`). To preview locally: `cd docs && python -m http.server`.

### Automation

* `.github/workflows/daily.yml`: every morning, the full refresh, committed.
* `.github/workflows/live.yml`: updates the site within a few minutes of every final (`hike2vec/live.py`).
  GitHub's cron is best-effort and can go hours without firing, so a live run doesn't just look once. While games
  are in progress or kick off within two hours, it polls ESPN's scoreboard every minute (up to 45 minutes) and
  refreshes as soon as a game ends that the site doesn't have. The refresh takes about a minute, then the run
  commits and redeploys. At the end of each run, if games are still going, it starts its own next run, so one cron
  firing carries the updates through a whole slate. With no games near, a run takes a few seconds and installs
  nothing. Games that ended in the last 36 hours are re-fetched on every refresh, in case ESPN corrects a stat.
* `.github/workflows/retrain.yml`: monthly retrain and backtest, or on demand.
* `.github/workflows/pages.yml`: deploys `docs/` to GitHub Pages. The other workflows call it after they push.
* `.github/workflows/tests.yml`: unit tests.

Enable Pages once: **Settings → Pages → Source → GitHub Actions**. Link previews and the sitemap use
`HIKE2VEC_SITE_URL` (default `https://mkearney.github.io/hike2vec`); set it and add `docs/CNAME` if the site gets its
own domain.

## Layout

```
hike2vec/            python package
  config.py          league, paths, season calendar (HIKE2VEC_LEAGUE; only nfl for now)
  espn.py            schedule, compact game summaries, injuries, depth charts, rosters
  parse.py           summaries -> games, plays (with passer, rusher, target), player box scores
  epa.py             expected points model and EPA
  ratings.py         adjusted ratings (ridge snapshots), Elo, Kalman
  qb.py              starters and point-in-time quarterback values
  features.py        point-in-time modelling table
  model.py           linear model, matchup network, rating baselines, backtest, blend
  players.py         player EPA by role, season and career tables
  playoffs.py        season simulation, seeding, tiebreakers, bracket
  style.py           team tendencies, factor model, archetypes
  pipeline.py        end to end;  export.py: site JSON;  site.py, share.py, brand.py: page shells and images
  live.py            new-final check for the live workflow
artifacts/nfl/       fitted models, backtest, style model and names
history/nfl/         closing lines and pre-kickoff forecasts kept across runs
docs/                static site: index.html (choose a league), assets/ (shared app), nfl/
```
