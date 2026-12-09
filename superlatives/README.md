# Season superlatives and record book
Published at `/superlatives/` on the tracker site. The refresh workflow rebuilds it on every run (and once a day), after the tracker. Past seasons' box scores are saved in `boxes/` so only the current season is pulled from ESPN each time.

    python3 superlatives/fetch.py site/superlatives/boxes > data.json   # needs ESPN_COOKIE; writes one box-score file per season
    python3 superlatives/build.py data.json site/superlatives/index.html  # page loads boxes/<year>.json when a game is opened

`fetch.py` pulls every season the league has on ESPN (2015 on), plus this season's weekly box scores for the lineup awards. The page computes superlatives, season stats, the playoff bracket and the all-time record book from that data.
