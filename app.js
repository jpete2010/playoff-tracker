{
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const $ = id => document.getElementById(id);
const RH = 56;
let D = JSON.parse($('seed').textContent), picks = {}, live = false, mode = 'now';
try { mode = localStorage.getItem('ff-mode') || 'now'; } catch (e) {}
try { picks = JSON.parse(localStorage.getItem('ff-picks-w14') || '{}'); } catch (e) {}
const savePicks = () => { try { localStorage.setItem('ff-picks-w14', JSON.stringify(picks)); } catch (e) {} };
const nm = t => t.name;
const fmtTime = iso => new Date(iso).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' });

function render() {
  const E = makeEngine(D), open = E.open, team = Object.fromEntries(D.teams.map(t => [t.id, t]));
  const key = g => g.h + '-' + g.a;
  const favored = g => (g.hwp ?? 0.5) >= 0.5 ? 'H' : 'A';
  const liveRes = g => g.w !== 'U' ? g.w : mode === 'proj' ? favored(g) : g.hs + g.as === 0 ? 'N' : g.hs > g.as ? 'H' : g.hs < g.as ? 'A' : favored(g);
  for (const k in picks) if (!open.some(g => key(g) === k)) delete picks[k];
  const outcome = open.map(g => picks[key(g)] || liveRes(g));
  const custom = open.some(g => picks[key(g)]);
  const probs = open.map(g => g.hwp ?? 0.5);
  const T = E.table(outcome), O = E.outlook(probs);
  const pre = makeEngine({ ...D, games: D.games.filter(g => g.wk < D.week) }).table([]);

  // headline
  const ins = T.order.slice(0, D.playoffTeams), lastIn = team[ins[ins.length - 1]], firstOut = team[T.order[D.playoffTeams]];
  const scoring = open.some(g => g.hs + g.as > 0);
  $('headline').textContent = custom ? 'Your what-if: ' + nm(lastIn) + ' grabs the last spot'
    : (mode === 'proj' ? 'Projected: ' : scoring ? 'If it ended now, ' : 'Going into Week ' + D.week + ', ') + nm(lastIn) + ' holds the last spot over ' + nm(firstOut);
  $('upd').textContent = (live ? 'Live data, updated ' : 'Updated ') + fmtTime(D.updatedAt);
  $('dot').classList.toggle('live', scoring && open.length > 0);
  const cl = D.teams.filter(t => O[t.id].clinched).length, el = D.teams.filter(t => O[t.id].eliminated).length;
  $('sum').textContent = cl + ' clinched · ' + (D.teams.length - cl - el) + ' still alive for ' + (D.playoffTeams - cl) + ' spots';
  for (const b of document.querySelectorAll('#mode button')) b.setAttribute('aria-pressed', b.dataset.m === mode);
  $('modenote').textContent = mode === 'proj' ? 'Every game counts for the team ESPN favors right now.' : 'Games in progress count for whoever is ahead. Games not started yet don\'t count, so before kickoff this matches ESPN\'s standings.';
  $('what').classList.toggle('on', custom); $('reset').hidden = !custom;

  // ladder
  const rows = $('rows'); rows.style.height = D.teams.length * RH + 'px';
  if (!rows.querySelector('.cut')) rows.insertAdjacentHTML('beforeend', '<div class="cut" style="top:' + D.playoffTeams * RH + 'px"><b>PLAYOFF LINE</b></div>');
  T.order.forEach((id, idx) => {
    let el = rows.querySelector('[data-id="' + id + '"]');
    if (!el) { el = document.createElement('div'); el.className = 'row'; el.dataset.id = id; rows.appendChild(el); }
    const t = team[id], r = T.rec[id], p = pre.rec[id], o = O[id];
    const dw = r.w - p.w, dl = r.l - p.l;
    const chg = dw ? '<span class="chg">+W</span> ' : dl ? '<span class="chg l">+L</span> ' : '';
    const div = D.divisions.find(d => d.id === t.div).name;
    const badge = o.clinched ? '<span class="badge b-cl">Clinched</span>' : o.eliminated ? '<span class="badge b-el">Out</span>'
      : o.winAndIn ? '<span class="badge b-wi">Win &amp; in</span>' : '<span class="badge b-al">Alive</span>';
    el.className = 'row' + (idx < D.playoffTeams ? ' in' : '');
    el.style.transform = 'translateY(' + idx * RH + 'px)';
    el.innerHTML = '<span class="seed">' + (idx + 1) + '</span><span class="nm">' + esc(nm(t)) + '<small>' + esc(div) + (T.divWinners.has(id) ? ' leader' : '') + '</small></span>'
      + '<span class="num">' + chg + r.w + '-' + r.l + (r.t ? '-' + r.t : '') + '</span><span class="num">' + T.pf(id).toFixed(1) + '</span><span class="num">' + T.pa(id).toFixed(1) + (id === 11 ? ' 😂' : '') + '</span>'
      + '<span class="num">' + (o.clinched ? '100%' : o.eliminated ? '0%' : Math.round(o.odds * 100) + '%') + '</span>' + badge;
  });

  // matchups
  $('games').innerHTML = open.map((g, k) => {
    const h = team[g.h], a = team[g.a], res = outcome[k], pk = picks[key(g)] || '', hp = Math.round((g.hwp ?? .5) * 100);
    const side = (t, s, pj, on) => '<div class="side' + (on ? ' win' : '') + '"><span class="nm">' + esc(nm(t)) + '</span><span class="sc">' + s.toFixed(1) + '</span><span class="pr">Projected ' + pj.toFixed(1) + '</span></div>';
    const btn = (v, label) => '<button data-k="' + key(g) + '" data-v="' + v + '" aria-pressed="' + (pk === v) + '">' + esc(label) + '</button>';
    return '<article class="g">' + side(h, g.hs, g.hp ?? 0, res === 'H') + side(a, g.as, g.ap ?? 0, res === 'A')
      + '<div class="pr" style="margin-top:6px">ESPN win chance: ' + esc(nm(h)) + ' ' + hp + '%, ' + esc(nm(a)) + ' ' + (100 - hp) + '%</div><div class="wp" title="ESPN win probability" aria-label="' + esc(nm(h)) + ' ' + hp + '% to win"><i style="width:' + hp + '%"></i></div>'
      + '<div class="pick">' + btn('H', nm(h) + ' wins') + btn('', res === 'N' ? 'Not started' : 'Live') + btn('A', nm(a) + ' wins') + '</div></article>';
  }).join('') || '<p class="note">All of this week\'s games are final. The ladder above is the final playoff field.</p>';
}

$('games').addEventListener('click', e => {
  const b = e.target.closest('button[data-k]'); if (!b) return;
  if (b.dataset.v) picks[b.dataset.k] = b.dataset.v; else delete picks[b.dataset.k];
  savePicks(); render();
});
$('mode').addEventListener('click', e => {
  const b = e.target.closest('button[data-m]'); if (!b) return;
  mode = b.dataset.m; try { localStorage.setItem('ff-mode', mode); } catch (x) {} render();
});
$('reset').addEventListener('click', () => { picks = {}; savePicks(); render(); });
render();

// when hosted with a data.json beside the page (GitHub Pages), poll it every minute
async function poll() {
  try {
    const r = await fetch('data.json?t=' + Date.now(), { cache: 'no-store' });
    if (r.ok) { const n = await r.json(); if (n && n.teams && n.games && n.updatedAt > D.updatedAt) { D = n; live = true; render(); } }
  } catch (e) {}
}
// on github.io, also read the live-data branch (updated every 2 minutes during games)
const gh = location.hostname.match(/^([^.]+)\.github\.io$/), ghRepo = gh && location.pathname.split('/')[1];
async function pollLive() {
  if (!gh || !ghRepo) return;
  try {
    const r = await fetch('https://api.github.com/repos/' + gh[1] + '/' + ghRepo + '/contents/data.json?ref=live-data&t=' + Date.now(), { headers: { Accept: 'application/vnd.github.raw+json' }, cache: 'no-store' });
    if (r.ok) { const n = await r.json(); if (n && n.teams && n.games && n.updatedAt > D.updatedAt) { D = n; live = true; render(); } }
  } catch (e) {}
}
if (location.protocol === 'https:' && !/claude\.ai|claudeusercontent/.test(location.hostname)) { poll(); pollLive(); setInterval(poll, 60000); setInterval(pollLive, 90000); }

// live updates from the shared store
(async () => {
  try {
    const db = await window.claude?.use?.('db'); if (!db) return;
    db.doc('live/state').onSnapshot(snap => {
      if (!snap.exists) return;
      const v = snap.data();
      if (v && Array.isArray(v.live) && v.updatedAt && v.updatedAt >= D.updatedAt) { D = { ...D, updatedAt: v.updatedAt, games: D.games.filter(g => g.wk !== v.week).concat(v.live) }; live = true; render(); return; }
      if (v && v.json) { const n = JSON.parse(v.json); if (n && n.teams && n.games && (!D.updatedAt || n.updatedAt >= D.updatedAt)) { D = n; live = true; render(); } }
    }, () => {});
  } catch (e) {}
})();
}
