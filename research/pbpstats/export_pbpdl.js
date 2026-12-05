// Export the pbpstats.com download kept in the built-in browser's IndexedDB 'pbpdl' (store 'g', key "<season>|<GameId>").
// Run with javascript_exec on a https://www.pbpstats.com tab. Set SEASON and CHUNK (0, 1, 2 ... 300 games each).
// Returns text: header lines then one row per player-game (P) and lineup-game (L):
//   type|season|game_id|date|side|team|opp|entity_id|name|seconds|k=v;k=v...   (count stats only, zeros dropped)
// End the call with + '\n' + '#'.repeat(130000) so the tool saves it to a file (save_result.py rule).
const SEASON = '/*SEASON*/', CHUNK = Number('/*CHUNK*/') || 0, PER = 300;
const db = await new Promise((res, rej) => { const r = indexedDB.open('pbpdl', 1); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
const all = await new Promise(res => { const t = db.transaction('g').objectStore('g').getAll(IDBKeyRange.bound(SEASON + '|', SEASON + '|~')); t.onsuccess = () => res(t.result); });
all.sort((a, b) => a.game.Date < b.game.Date ? -1 : a.game.Date > b.game.Date ? 1 : (a.game.GameId < b.game.GameId ? -1 : 1));
const part = all.slice(CHUNK * PER, (CHUNK + 1) * PER);
const sec = m => { const [a, b] = String(m || '0:0').split(':').map(Number); return (a || 0) * 60 + (b || 0); };
const out = ['###PBPDL|season=' + SEASON + '|chunk=' + CHUNK + '|games=' + part.length + '|of=' + all.length + '|chunks=' + Math.ceil(all.length / PER),
  'type|season|game_id|date|side|team|opp|entity_id|name|seconds|stats'];
for (const r of part) {
  const g = r.game, T = { Home: [g.HomeTeamAbbreviation, g.AwayTeamAbbreviation], Away: [g.AwayTeamAbbreviation, g.HomeTeamAbbreviation] };
  for (const [typ, blk] of [['P', r.player], ['L', r.lineup]]) for (const side of ['Home', 'Away']) for (const p of (blk[side] || [])) {
    const kv = Object.entries(p).filter(([k]) => !['EntityId', 'Name', 'Minutes'].includes(k)).map(([k, v]) => k.replace(/ /g, '') + '=' + v).join(';');
    out.push([typ, SEASON, g.GameId, g.Date, side, T[side][0], T[side][1], p.EntityId, p.Name, sec(p.Minutes), kv].join('|'));
  }
}
out.join('\n')
