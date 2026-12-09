// Playoff logic for an ESPN H2H league with divisions.
// Assumptions: division winners make the playoffs and take the top seeds;
// remaining spots go by record; ties by head-to-head record among the tied
// teams, then by total points for.
function makeEngine(D) {
  const ids = D.teams.map(t => t.id);
  const divOf = Object.fromEntries(D.teams.map(t => [t.id, t.div]));
  const done = D.games.filter(g => g.w !== 'U');
  const open = D.games.filter(g => g.w === 'U');
  const basePF = Object.fromEntries(ids.map(i => [i, 0]));
  const basePA = Object.fromEntries(ids.map(i => [i, 0]));
  for (const g of D.games) { basePF[g.h] += g.hs; basePF[g.a] += g.as; basePA[g.h] += g.as; basePA[g.a] += g.hs; }

  // outcome: array of 'H'|'A'|'T' per open game
  function table(outcome, pfAdj) {
    const rec = Object.fromEntries(ids.map(i => [i, { w: 0, l: 0, t: 0 }]));
    const res = done.map(g => [g.h, g.a, g.w]).concat(open.map((g, k) => [g.h, g.a, outcome[k]]));
    for (const [h, a, w] of res) {
      if (w === 'N') continue;
      if (w === 'H') { rec[h].w++; rec[a].l++; }
      else if (w === 'A') { rec[a].w++; rec[h].l++; }
      else { rec[h].t++; rec[a].t++; }
    }
    const pf = i => basePF[i] + (pfAdj && pfAdj[i] || 0);
    const pct = r => (r.w + r.t / 2) / Math.max(1, r.w + r.l + r.t);
    function h2h(group) {
      const s = new Set(group), o = Object.fromEntries(group.map(i => [i, { w: 0, l: 0, t: 0 }]));
      for (const [h, a, w] of res) if (w !== 'N' && s.has(h) && s.has(a)) {
        if (w === 'H') { o[h].w++; o[a].l++; } else if (w === 'A') { o[a].w++; o[h].l++; } else { o[h].t++; o[a].t++; }
      }
      return Object.fromEntries(group.map(i => [i, o[i].w + o[i].l + o[i].t ? pct(o[i]) : 0.5]));
    }
    function breakTie(group) {
      if (group.length < 2) return group;
      const hp = h2h(group);
      const vals = [...new Set(group.map(i => hp[i]))].sort((a, b) => b - a);
      if (vals.length === 1) return [...group].sort((a, b) => pf(b) - pf(a) || a - b);
      return vals.flatMap(v => breakTie(group.filter(i => hp[i] === v)));
    }
    function rank(list) {
      const vals = [...new Set(list.map(i => pct(rec[i])))].sort((a, b) => b - a);
      return vals.flatMap(v => breakTie(list.filter(i => pct(rec[i]) === v)));
    }
    const divs = D.divisions.map(d => rank(ids.filter(i => divOf[i] === d.id)));
    const winners = rank(divs.map(d => d[0]));
    const rest = rank(ids.filter(i => !winners.includes(i)));
    const order = winners.concat(rest);
    return { order, rec, pf, pa: i => basePA[i], divWinners: new Set(winners) };
  }

  const n = open.length, N = 1 << n;
  const outcomeOf = m => open.map((g, k) => (m >> k) & 1 ? 'A' : 'H');
  const isIn = (o, i, adj) => table(o, adj).order.indexOf(i) < D.playoffTeams;

  // Per-team status across every win/loss combination of the open games.
  function outlook(probs) {
    const BIG = 1e6, out = {};
    for (const i of ids) {
      let always = true, ever = false, winIn = true, myGame = open.findIndex(g => g.h === i || g.a === i), odds = 0, count = 0;
      for (let m = 0; m < N; m++) {
        const o = outcomeOf(m);
        const worst = isIn(o, i, { [i]: -BIG }), best = isIn(o, i, { [i]: BIG }), now = isIn(o, i);
        if (!worst) always = false;
        if (best) ever = true;
        if (myGame >= 0) {
          const g = open[myGame], won = (o[myGame] === 'H') === (g.h === i);
          if (won && !worst) winIn = false;
        }
        if (now) {
          count++;
          let p = 1; o.forEach((r, k) => { const hp = probs[k]; p *= r === 'H' ? hp : 1 - hp; });
          odds += p;
        }
      }
      out[i] = { clinched: always, eliminated: !ever, winAndIn: myGame >= 0 && winIn && !always, odds, count, total: N };
    }
    return out;
  }
  return { table, outlook, open, basePF };
}
if (typeof module !== 'undefined') module.exports = { makeEngine };
