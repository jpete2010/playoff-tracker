#!/usr/bin/env python3
"""Pull every season of the ESPN league and print the superlatives page's data JSON.
ESPN cookies come from the ESPN_COOKIE env var (GitHub) or the environment's network secret (Claude cloud)."""
import json, os, sys, urllib.request, datetime, statistics, collections

LEAGUE, SEASON = 753911, 2026
BASE = "https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl"
HDRS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
if os.environ.get("ESPN_COOKIE"):
    HDRS["Cookie"] = os.environ["ESPN_COOKIE"]


def get(url):
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=HDRS), timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit(f"ESPN returned {e.code} for {url.split('?')[0]}")


def season_url(y, views, extra=""):
    v = "&".join(f"view={x}" for x in views)
    if y < 2018:
        return f"{BASE}/leagueHistory/{LEAGUE}?seasonId={y}&{v}{extra}"
    return f"{BASE}/seasons/{y}/segments/0/leagues/{LEAGUE}?{v}{extra}"


def load(y, views, extra=""):
    d = get(season_url(y, views, extra))
    return d[0] if isinstance(d, list) else d


r2 = lambda x: round((x or 0) * 100) / 100
cur = load(SEASON, ["mTeam", "mMatchupScore", "mSettings", "mStatus"])
years = sorted(set(cur["status"].get("previousSeasons", [])) | {SEASON})

names = {}
seasons = {}
for y in years:
    d = cur if y == SEASON else load(y, ["mTeam", "mMatchupScore", "mSettings"])
    for m in d.get("members", []):
        names[m["id"]] = f"{m.get('firstName', '').strip()} {m.get('lastName', '').strip()}".strip() or m.get("displayName")
    ss = d["settings"]["scheduleSettings"]
    teams = []
    for t in d["teams"]:
        rec = t["record"]["overall"]
        tc = t.get("transactionCounter") or {}
        teams.append({"id": t["id"], "o": t.get("primaryOwner") or (t.get("owners") or ["?"])[0],
                      "name": (t.get("name") or f"{t.get('location', '')} {t.get('nickname', '')}").strip(),
                      "w": rec["wins"], "l": rec["losses"], "t": rec["ties"], "pf": r2(rec["pointsFor"]), "pa": r2(rec["pointsAgainst"]),
                      "seed": t.get("playoffSeed"), "fin": t.get("rankCalculatedFinal") or 0, "div": t.get("divisionId"),
                      "adds": tc.get("acquisitions", 0), "trades": tc.get("trades", 0), "moves": tc.get("moveToActive", 0)})
    games = []
    for m in d.get("schedule", []):
        h, a = m.get("home"), m.get("away")
        g = {"wk": m["matchupPeriodId"], "tier": {"NONE": "R", "WINNERS_BRACKET": "W", "WINNERS_CONSOLATION_LADDER": "WC",
                                                  "LOSERS_CONSOLATION_LADDER": "LC"}.get(m.get("playoffTierType", "NONE"), "X"),
             "h": h["teamId"], "hs": r2(h.get("totalPoints")), "w": {"HOME": "H", "AWAY": "A", "TIE": "T"}.get(m.get("winner"), "U")}
        if a:
            g.update(a=a["teamId"], **{"as": r2(a.get("totalPoints"))})
        games.append(g)
    seasons[y] = {"year": y, "league": d["settings"]["name"], "regWeeks": ss["matchupPeriodCount"],
                  "playoffTeams": ss["playoffTeamCount"], "divisions": [v["name"] for v in ss.get("divisions", [])],
                  "teams": teams, "games": games}

# ---- box scores for every game (ESPN keeps player-level box scores from 2018 on) ----
# Written as one compact file per season into BOX_DIR (argv[1]); the page loads them when a game is opened.
SLOTS_L = ["QB", "TQB", "RB", "RB/WR", "WR", "WR/TE", "TE", "OP", "DT", "DE", "LB", "DL", "CB", "S", "DB", "DP", "D/ST", "K", "P", "HC", "Bench", "IR", "?", "FLEX"]
POS_L = {1: "QB", 2: "RB", 3: "WR", 4: "TE", 5: "K", 16: "D/ST"}
SLOT_ORDER = [0, 1, 2, 3, 4, 5, 6, 23, 7, 16, 17, 20, 21]
BOX_DIR = sys.argv[1] if len(sys.argv) > 1 else None
box_years = []
if BOX_DIR:
    os.makedirs(BOX_DIR, exist_ok=True)
    for y in years:
        if y < 2018:
            continue
        if y != SEASON and os.path.exists(os.path.join(BOX_DIR, f"{y}.json")):
            box_years.append(y)  # past seasons don't change: reuse the saved file
            continue
        wks = sorted({g["wk"] for g in seasons[y]["games"] if g["w"] != "U" or (y == SEASON and g["wk"] == cur["status"].get("currentMatchupPeriod"))})
        out_y = {}
        for wk in wks:
            b = load(y, ["mMatchupScore", "mBoxscore"], f"&scoringPeriodId={wk}")
            for m in b.get("schedule", []):
                if m["matchupPeriodId"] != wk:
                    continue
                for side in ("home", "away"):
                    t = m.get(side)
                    if not t or "rosterForCurrentScoringPeriod" not in t:
                        continue
                    pl = []
                    for e in t["rosterForCurrentScoringPeriod"]["entries"]:
                        pp = e["playerPoolEntry"]["player"]
                        proj = next((st.get("appliedTotal") for st in pp.get("stats", []) if st.get("statSourceId") == 1 and st.get("scoringPeriodId") == wk), None)
                        sl = e["lineupSlotId"]
                        pl.append([pp["fullName"], POS_L.get(pp.get("defaultPositionId"), "?"), SLOTS_L[sl] if sl < len(SLOTS_L) else "?",
                                   r2(e["playerPoolEntry"].get("appliedStatTotal")), r2(proj) if proj is not None else None,
                                   SLOT_ORDER.index(sl) if sl in SLOT_ORDER else 99])
                    pl.sort(key=lambda x: (x[5], -x[3]))
                    out_y[f"{wk}|{t['teamId']}"] = [x[:5] for x in pl]
        with open(os.path.join(BOX_DIR, f"{y}.json"), "w") as f:
            json.dump(out_y, f, separators=(",", ":"))
        box_years.append(y)

# ---- current season lineup detail (box scores) ----
SLOTS = {0: [1], 2: [2], 4: [3], 6: [4], 16: [16], 17: [5], 23: [2, 3, 4]}  # lineup slot -> eligible default positions
counts = {int(k): v for k, v in cur["settings"]["rosterSettings"]["lineupSlotCounts"].items() if v and int(k) in SLOTS}
order = [s for s in (0, 2, 4, 6, 16, 17, 23) if s in counts]
POS = {1: "QB", 2: "RB", 3: "WR", 4: "TE", 5: "K", 16: "D/ST"}
lineups = []   # per team-week: actual, optimal
pweeks = []    # notable player weeks
done_weeks = sorted({g["wk"] for g in seasons[SEASON]["games"] if g["tier"] == "R" and g["w"] != "U"})
for wk in done_weeks:
    b = load(SEASON, ["mMatchupScore", "mBoxscore"], f"&scoringPeriodId={wk}")
    for m in b["schedule"]:
        if m["matchupPeriodId"] != wk:
            continue
        for side in ("home", "away"):
            t = m.get(side)
            if not t or "rosterForCurrentScoringPeriod" not in t:
                continue
            pl = []
            for e in t["rosterForCurrentScoringPeriod"]["entries"]:
                p = e["playerPoolEntry"]
                proj = next((st.get("appliedTotal") for st in p["player"].get("stats", [])
                             if st.get("statSourceId") == 1 and st.get("scoringPeriodId") == wk), None)
                pl.append({"pid": p["player"]["id"], "n": p["player"]["fullName"], "pos": p["player"]["defaultPositionId"],
                           "pts": r2(p.get("appliedStatTotal")), "proj": r2(proj) if proj is not None else None,
                           "start": e["lineupSlotId"] not in (20, 21)})
            actual = r2(sum(x["pts"] for x in pl if x["start"]))
            pool = sorted(pl, key=lambda x: -x["pts"])
            used, opt = set(), 0
            for s in order:
                for _ in range(counts[s]):
                    for i, x in enumerate(pool):
                        if i not in used and x["pos"] in SLOTS[s]:
                            used.add(i); opt += x["pts"]; break
            lineups.append({"wk": wk, "tid": t["teamId"], "act": actual, "opt": r2(opt), "proj": r2(t.get("totalProjectedPoints"))})
            for x in pl:
                pweeks.append({"pid": x["pid"], "wk": wk, "tid": t["teamId"], "n": x["n"], "pos": POS.get(x["pos"], "?"), "pts": x["pts"], "proj": x["proj"], "start": x["start"]})

starters = [p for p in pweeks if p["start"]]
benched = [p for p in pweeks if not p["start"]]
mvp = {}
for p in starters:
    k = (p["tid"], p["n"])
    mvp[k] = mvp.get(k, 0) + p["pts"]
# ---- waiver / free-agent pickups: points scored as a starter for the team that added them ----
adds = {}
seen = set()
txcache = {}
latest_tx = (max(done_weeks) if done_weeks else 0) + 1
for sp in range(1, latest_tx + 1):
    txcache[sp] = load(SEASON, ["mTransactions2"], f"&scoringPeriodId={sp}").get("transactions", [])
    for tx in txcache[sp]:
        if tx.get("id") in seen or tx.get("status") != "EXECUTED" or tx.get("type") not in ("WAIVER", "FREEAGENT"):
            continue
        seen.add(tx["id"])
        for it in tx.get("items", []):
            if it.get("type") == "ADD":
                k = (it["toTeamId"], it["playerId"])
                wk = tx.get("scoringPeriodId") or sp
                if k not in adds or wk < adds[k]["wk"]:
                    adds[k] = {"tid": it["toTeamId"], "pid": it["playerId"], "wk": wk, "how": "Waivers" if tx["type"] == "WAIVER" else "Free agent"}
pickups = []
for (tid, pid), a in adds.items():
    ws = [p for p in pweeks if p["tid"] == tid and p["pid"] == pid and p["wk"] >= a["wk"]]
    st = [p for p in ws if p["start"]]
    if not ws:
        continue
    pickups.append({**a, "n": ws[0]["n"], "pos": ws[0]["pos"], "starts": len(st), "pts": r2(sum(p["pts"] for p in st)),
                    "total": r2(sum(p["pts"] for p in ws))})
pickups.sort(key=lambda x: -x["pts"])

# ---- full roster history per team: every player who spent a week on the roster ----
draft = {}
for pk in (load(SEASON, ["mDraftDetail"]).get("draftDetail") or {}).get("picks", []):
    draft[(pk["teamId"], pk["playerId"])] = pk.get("roundId")
pickups = [x for x in pickups if (x["tid"], x["pid"]) not in draft]  # drafted, dropped and re-added: count as drafted
latest = max(done_weeks) if done_weeks else 0
rosters = {}
for p in pweeks:
    r = rosters.setdefault(p["tid"], {}).setdefault(p["pid"], {"n": p["n"], "pos": p["pos"], "wks": 0, "st": 0, "sp": 0, "bp": 0, "first": p["wk"], "last": p["wk"], "spj": 0})
    r["wks"] += 1; r["first"] = min(r["first"], p["wk"]); r["last"] = max(r["last"], p["wk"])
    if p["start"]:
        r["st"] += 1; r["sp"] += p["pts"]; r["spj"] += p["proj"] or 0
    else:
        r["bp"] += p["pts"]
roster_out = {}
for tid, ps in rosters.items():
    rows = []
    for pid, r in ps.items():
        if (tid, pid) in draft:
            how = f"Drafted, round {draft[(tid, pid)]}"
        elif (tid, pid) in adds:
            a = adds[(tid, pid)]
            how = f"{a['how']}, week {a['wk']}"
        else:
            how = "Trade"
        rows.append({"n": r["n"], "pos": r["pos"], "how": how, "wks": r["wks"], "st": r["st"], "sp": r2(r["sp"]), "spj": r2(r["spj"]), "bp": r2(r["bp"]),
                     "on": r["last"] == latest, "span": f"{r['first']}-{r['last']}" if r["first"] != r["last"] else str(r["first"])})
    rows.sort(key=lambda x: -(x["sp"] + x["bp"]))
    roster_out[str(tid)] = rows

# ---- trades: ESPN's league activity feed (messageTypeId 244 = player moved in an accepted trade) ----
comm_url = (f"{BASE}/seasons/{SEASON}/segments/0/leagues/{LEAGUE}/communication/?view=kona_league_communication")
flt = {"topics": {"filterType": {"value": ["ACTIVITY_TRANSACTIONS"]}, "limit": 500, "limitPerMessageSet": {"value": 50},
                  "offset": 0, "sortMessageDate": {"sortPriority": 1, "sortAsc": False}, "filterIncludeMessageTypeIds": {"value": [244]}}}
comm = json.load(urllib.request.urlopen(urllib.request.Request(comm_url, headers={**HDRS, "x-fantasy-filter": json.dumps(flt)}), timeout=60))
# map a timestamp to the scoring period it falls in, using executed transactions' dates
stamps = sorted((tx["proposedDate"], tx["scoringPeriodId"]) for sp in range(1, latest_tx + 1) for tx in txcache.get(sp, [])
                if tx.get("proposedDate") and tx.get("scoringPeriodId"))
def period_of(ms):
    sp = 1
    for d0, p0 in stamps:
        if d0 <= ms: sp = p0
        else: break
    return sp
pname = {p["pid"]: (p["n"], p["pos"]) for p in pweeks}
trades = []
for topic in comm.get("topics", []):
    msgs = [m for m in topic.get("messages", []) if m.get("messageTypeId") == 244]
    if not msgs:
        continue
    sp = period_of(topic.get("date", 0))
    teams = sorted({m["from"] for m in msgs} | {m["to"] for m in msgs})
    sides = []
    for tid in teams:
        pls = []
        for m in msgs:
            if m["to"] != tid:
                continue
            pid = m["targetId"]
            ws = [p for p in pweeks if p["tid"] == tid and p["pid"] == pid and p["wk"] >= sp]
            n, pos = pname.get(pid, (f"Player {pid}", "?"))
            pls.append({"n": n, "pos": pos, "sp": r2(sum(p["pts"] for p in ws if p["start"])),
                        "tot": r2(sum(p["pts"] for p in ws)), "st": sum(1 for p in ws if p["start"]), "wks": len(ws)})
        pls.sort(key=lambda x: -x["tot"])
        sides.append({"tid": tid, "got": pls, "sp": r2(sum(x["sp"] for x in pls)), "tot": r2(sum(x["tot"] for x in pls))})
    trades.append({"wk": sp, "date": topic.get("date"), "sides": sides})
trades.sort(key=lambda t: t["date"] or 0)

starts = {}
for p in starters:
    if p["pos"] in ("K", "D/ST"):
        continue
    x = starts.setdefault((p["tid"], p["n"]), {"pos": p["pos"], "g": 0, "pts": 0})
    x["g"] += 1; x["pts"] += p["pts"]
team_lvp = {}
for (tid, n), x in starts.items():
    if x["g"] >= 3 and (tid not in team_lvp or x["pts"] / x["g"] < team_lvp[tid]["ppg"]):
        team_lvp[tid] = {"n": n, "pos": x["pos"], "g": x["g"], "pts": r2(x["pts"]), "ppg": r2(x["pts"] / x["g"])}
team_mvp = {}
for (tid, n), v in mvp.items():
    if v > team_mvp.get(tid, ("", -1e9))[1]:
        team_mvp[tid] = (n, r2(v))

out = {"leagueId": LEAGUE, "season": SEASON,
       "updatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
       "names": names, "seasons": [seasons[y] for y in years],
       "lineups": lineups,
       "topPlayerWeeks": sorted(starters, key=lambda p: -p["pts"])[:10],
       "worstStarts": sorted(starters, key=lambda p: p["pts"])[:10],
       "booms": sorted([p for p in starters if p["proj"] is not None], key=lambda p: -(p["pts"] - p["proj"]))[:5],
       "busts": sorted([p for p in starters if p["proj"] is not None], key=lambda p: p["pts"] - p["proj"])[:5],
       "benchBlunders": sorted(benched, key=lambda p: -p["pts"])[:10],
       "teamMvp": {str(k): {"n": v[0], "pts": v[1]} for k, v in team_mvp.items()},
       "pickups": pickups,
       "boxYears": box_years,
       "trades": trades,
       "rosters": roster_out,
       "teamLvp": {str(k): v for k, v in team_lvp.items()}}
print(json.dumps(out, separators=(",", ":")))
