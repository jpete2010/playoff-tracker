# Season superlatives and record book (draft)
Not published yet: GitHub Pages only deploys `main`, so this folder on its own branch stays off the live site.

    python3 superlatives/fetch.py site/boxes > data.json   # needs ESPN_COOKIE; writes one box-score file per season
    python3 superlatives/build.py data.json site/index.html  # page loads site/boxes/<year>.json when a game is opened

`fetch.py` pulls every season the league has on ESPN (2015 on), plus this season's weekly box scores for the lineup awards. The page computes superlatives, season stats, the playoff bracket and the all-time record book from that data.
