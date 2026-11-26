# hike2vec

Power ratings, game forecasts, quarterback and player values, team style identities, and playoff odds for the NFL.
It's the football sibling of [hoop2vec](https://github.com/mkearney/hoop2vec): same design, same approach, built from
free public data (ESPN), with every forecast made from what was known before kickoff and graded on seasons the
models never saw.

Work in progress. The data pipeline and models run end to end (`python -m hike2vec daily`); the front end is next.

## Usage

```bash
pip install -r requirements.txt
python -m hike2vec daily      # refresh the season -> EPA, ratings, forecasts, playoff odds, site JSON
python -m hike2vec backtest   # same + season-ahead backtest of every model
python -m hike2vec site       # rewrite the page shells
```
