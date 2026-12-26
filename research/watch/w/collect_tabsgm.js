return (async () => {
const DATE = "/*DATE*/";
const ABBR = {"Atlanta Hawks":"ATL","Boston Celtics":"BOS","Brooklyn Nets":"BRK","Charlotte Hornets":"CHO","Chicago Bulls":"CHI","Cleveland Cavaliers":"CLE","Dallas Mavericks":"DAL","Denver Nuggets":"DEN","Detroit Pistons":"DET","Golden State Warriors":"GSW","Houston Rockets":"HOU","Indiana Pacers":"IND","LA Clippers":"LAC","Los Angeles Clippers":"LAC","LA Lakers":"LAL","Los Angeles Lakers":"LAL","Memphis Grizzlies":"MEM","Miami Heat":"MIA","Milwaukee Bucks":"MIL","Minnesota Timberwolves":"MIN","New Orleans Pelicans":"NOP","New York Knicks":"NYK","Oklahoma City Thunder":"OKC","Orlando Magic":"ORL","Philadelphia 76ers":"PHI","Phoenix Suns":"PHO","Portland Trail Blazers":"POR","Sacramento Kings":"SAC","San Antonio Spurs":"SAS","Toronto Raptors":"TOR","Utah Jazz":"UTA","Washington Wizards":"WAS"};
const API = "https://api.beta.tab.com.au/v1";
const get1 = u => new Promise(res => { const q = new XMLHttpRequest(); q.open("GET", u); q.setRequestHeader("accept", "application/json");
  q.onload = () => { try { res(q.status === 200 ? JSON.parse(q.responseText) : null); } catch (e) { res(null); } }; q.onerror = () => res(null); q.send(); });
const get = async u => { for (let i = 0; i < 5; i++) { const r = await get1(u); if (r) return r; await new Promise(z => setTimeout(z, 1500 * (i + 1))); } return null; };
const post = b => new Promise(res => { const q = new XMLHttpRequest(); q.open("POST", API + "/pricing-service/enquiry"); q.setRequestHeader("accept", "application/json");
  q.setRequestHeader("content-type", "application/json"); q.onload = () => { try { res(JSON.parse(q.responseText)); } catch (e) { res(null); } }; q.onerror = () => res(null); q.send(JSON.stringify(b)); });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const price = async ids => { const r = await post({clientDetails: {jurisdiction: "NSW", channel: "web"}, bets: [{type: "FIXED_ODDS", legs: [{type: "SAME_GAME_MULTI",
  propositions: ids.map(i => ({type: "WIN", propositionId: i}))}]}]}); const b = r && r.bets && r.bets[0];
  return !b ? "NA:noresp" : b.status === "ok" ? b.legs[0].odds.decimal : "NA:" + ((b.errors || [{}])[0].code || b.status); };
const aedt = iso => new Date(iso).toLocaleDateString("en-CA", {timeZone: "Australia/Sydney"});
const full = c => decodeURIComponent(((c.image || [])[0] || {}).url || "").split("/").pop().replace(/\.svg$/, "");
const strip = n => n.replace(/\s*\([A-Z]{2,3}\)\s*$/, "").trim();
const PAIRS = [["10+ Points", "10+ Rebounds", "pts10_reb10"], ["10+ Points", "10+ Assists", "pts10_ast10"], ["10+ Rebounds", "10+ Assists", "reb10_ast10"], ["8+ Rebounds", "8+ Assists", "reb8_ast8"]];
const out = [];
const list = await get(API + "/tab-info-service/sports/Basketball/competitions/NBA/matches?jurisdiction=NSW&numTopMarkets=1");
if (!list || !(list.matches || []).length) return "###TABSGM_ERROR|TAB match list unavailable after 5 tries - run collect_tabsgm.js again";
for (const mt of (list && list.matches) || []) {
  if (aedt(mt.startTime) !== DATE || !mt.sameGame || (mt.contestants || []).length !== 2) continue;
  const hc = mt.contestants.find(c => c.isHome), ac = mt.contestants.find(c => !c.isHome);
  const code = (ABBR[full(ac)] || full(ac)) + "@" + (ABBR[full(hc)] || full(hc));
  const j = await get(`${API}/bff-sports/sports/Basketball/competitions/NBA/matches/${encodeURIComponent(mt.name)}/same-game-multi?jurisdiction=NSW`);
  if (!j) { out.push("#nosgm|" + code); continue; }
  const M = {}, DD = {}, TD = {};
  // 15 Dec 2026: TAB changed its SGM page - milestone markets ("10+ Points") now sit in per-player columns as
  // {betOption, propositions} (no data array), and "Pick Your Own Line" holds nested arrays (the old walk crashed on them, so the
  // run logged nothing). Read both shapes; "Over 9.5" / "Over 7.5" from Pick Your Own Line fills a 10+ / 8+ leg TAB has no milestone for.
  const PY = {"Player Points Pick Your Own Line": "Points", "Player Rebounds Pick Your Own Line": "Rebounds", "Player Assists Pick Your Own Line": "Assists"};
  const walk = o => { if (Array.isArray(o)) o.forEach(walk); else if (o && typeof o === "object") {
      if (o.betOption) {
        const ps = [].concat(o.propositions || [], Array.isArray(o.data) ? o.data.flatMap(d => (d && d.propositions) || []) : []).flat(3);
        for (const p of ps) { if (!p || typeof p !== "object" || !p.name) continue;
          if (o.betOption === "Double-Double") DD[strip(p.name).replace(/ Double-Double$/, "")] = p.returnWin;
          else if (o.betOption === "Triple-Double") TD[strip(p.name).replace(/ Triple-Double$/, "")] = p.returnWin;
          else if (PY[o.betOption]) { const m = p.name.match(/^(.*) Over (\d+)\.5$/);
            if (m && p.isOpen !== false) { const key = "py:" + (+m[2] + 1) + "+ " + PY[o.betOption]; (M[key] = M[key] || {})[m[1].trim()] = {id: p.numberId, o: p.returnWin}; } }
          else if (p.isOpen !== false) (M[o.betOption] = M[o.betOption] || {})[strip(p.name)] = {id: p.numberId, o: p.returnWin}; } }
      for (const k in o) if (typeof o[k] === "object") walk(o[k]); } };
  walk(j);
  for (const k of Object.keys(M)) if (k.startsWith("py:")) { const b = k.slice(3); M[b] = M[b] || {}; for (const [w, v] of Object.entries(M[k])) if (!M[b][w]) M[b][w] = v; }
  const last = n => n.replace(/ (Jr\.?|Sr\.?|II|III|IV)$/, "").split(" ").pop().toLowerCase();
  const ddOf = (n, T) => { const k = Object.keys(T).find(t => last(t) === last(n) && t[0].toLowerCase() === n[0].toLowerCase()); return k ? T[k] : ""; };
  for (const [a, b, tag] of PAIRS) for (const who of Object.keys(M[a] || {})) {
    const B = (M[b] || {})[who]; if (!B) continue; const A = M[a][who];
    out.push([DATE, code, who, tag, A.o, B.o, await price([A.id, B.id]), ddOf(who, DD), ddOf(who, TD)].join("|")); await sleep(120);
  }
  // triple-double built as a 3-leg SGM (7 Dec 2026, Andrew: TAB stakes for double-double AND triple-double): pair "td3",
  // leg1 = 10+ points, leg2 = 10+ rebounds x 10+ assists (product of the two single prices)
  for (const who of Object.keys(M["10+ Points"] || {})) {
    const R = (M["10+ Rebounds"] || {})[who], S = (M["10+ Assists"] || {})[who]; if (!R || !S) continue; const P = M["10+ Points"][who];
    out.push([DATE, code, who, "td3", P.o, Math.round(R.o * S.o * 100) / 100, await price([P.id, R.id, S.id]), ddOf(who, DD), ddOf(who, TD)].join("|")); await sleep(120);
  }
}
return "###TABSGM\ndate|game|player|pair|leg1|leg2|sgm|dd|td\n" + out.join("\n");
})()
