#!/usr/bin/env python3
"""Pull ESPN league data and print the tracker's compact JSON.
ESPN cookies come from the environment's network secret (added by the proxy), never from this file."""
import json, os, sys, urllib.request, datetime
LEAGUE, SEASON, WEEK = 753911, 2026, 14
url = (f"https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{SEASON}/segments/0/leagues/{LEAGUE}"
       f"?view=mTeam&view=mSettings&view=mMatchupScore&view=mScoreboard&scoringPeriodId={WEEK}")
hdrs = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
if os.environ.get("ESPN_COOKIE"):
    hdrs["Cookie"] = os.environ["ESPN_COOKIE"]
req = urllib.request.Request(url, headers=hdrs)
try:
    j = json.load(urllib.request.urlopen(req, timeout=30))
except urllib.error.HTTPError as e:
    c = os.environ.get("ESPN_COOKIE", "")
    names = [part.split("=", 1)[0].strip() for part in c.split(";") if part.strip()]
    print(f"cookie check: length={len(c)} names={names} swid_braces={'SWID={' in c.replace(' ', '')}", file=sys.stderr)
    sys.exit(f"ESPN returned {e.code}")
r2 = lambda x: round((x or 0) * 100) / 100
ss = j["settings"]["scheduleSettings"]
W = {"HOME": "H", "AWAY": "A", "TIE": "T"}
games = []
for m in j["schedule"]:
    if m["matchupPeriodId"] > WEEK: continue
    h, a = m["home"], m["away"]
    g = {"wk": m["matchupPeriodId"], "h": h["teamId"], "a": a["teamId"],
         "hs": r2(h.get("totalPointsLive", h.get("totalPoints"))), "as": r2(a.get("totalPointsLive", a.get("totalPoints"))),
         "w": W.get(m.get("winner"), "U")}
    if m["matchupPeriodId"] == WEEK:
        g.update(hp=r2(h.get("totalProjectedPointsLive")), ap=r2(a.get("totalProjectedPointsLive")),
                 hwp=r2(h.get("winProbability", 0.5)))
    games.append(g)
d = {"league": j["settings"]["name"], "week": WEEK,
     "updatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
     "playoffTeams": ss["playoffTeamCount"], "divisions": [{"id": v["id"], "name": v["name"]} for v in ss["divisions"]],
     "teams": [{"id": t["id"], "name": (t.get("name") or f"{t.get('location','')} {t.get('nickname','')}").strip(),
                "abbrev": t.get("abbrev"), "div": t.get("divisionId"), "espnSeed": t.get("playoffSeed")} for t in j["teams"]],
     "games": games}
print(json.dumps(d, separators=(",", ":")))
