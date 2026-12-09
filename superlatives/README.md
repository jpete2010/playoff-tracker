# Season superlatives and record book (draft)
Not published yet: GitHub Pages only deploys `main`, so this folder on its own branch stays off the live site.

    python3 superlatives/fetch.py > data.json        # needs ESPN_COOKIE in the environment
    python3 superlatives/build.py data.json index.html

`fetch.py` pulls every season the league has on ESPN (2015 on), plus this season's weekly box scores for the lineup awards. The page computes superlatives, season stats, the playoff bracket and the all-time record book from that data.
