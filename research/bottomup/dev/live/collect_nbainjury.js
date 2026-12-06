// Official NBA injury report: the newest PDF, as base64 (6 Dec 2026). Run with javascript_tool on a tab at
// https://www.nba.com/players/injury-report (wait ~5 s after opening: the links are drawn by the page's script).
// /*LAST*/ = file name of the report already parsed this session ("" the first time): if no newer report exists the
// result is SAME|<name> and nothing is downloaded. Otherwise the result is B64|<name>|<base64>|END (~130 KB, so the tool
// saves it to a file): `python3 nba_injury.py b64 <that file> raw/nbainj` writes raw/nbainj/<name>.pdf and <name>.csv.
(async () => {
  const LAST = /*LAST*/"";
  for (let i = 0; i < 20 && !document.querySelector('a[href*="Injury-Report_"]'); i++) await new Promise(r => setTimeout(r, 500));
  const key = (h) => { const m = h.match(/Injury-Report_(\d{4})-(\d\d)-(\d\d)_(\d\d)_(\d\d)([AP]M)\.pdf/); if (!m) return -1;
    let hh = +m[4] % 12; if (m[6] === "PM") hh += 12; return +(m[1] + m[2] + m[3]) * 10000 + hh * 100 + +m[5]; };
  const links = [...new Set([...document.querySelectorAll('a[href*="Injury-Report_"]')].map(a => a.href))].filter(h => key(h) > 0);
  if (!links.length) return "ERROR|no injury report links on this page (wrong tab, or the page did not load)";
  links.sort((a, b) => key(a) - key(b));
  const url = links[links.length - 1]; const name = url.split("/").pop();
  if (name === LAST) return "SAME|" + name;
  const r = await fetch(url); if (!r.ok) return "ERROR|" + r.status + " fetching " + name;
  const b = new Uint8Array(await r.arrayBuffer()); let s = "";
  for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode.apply(null, b.subarray(i, i + 32768));
  return "B64|" + name + "|" + btoa(s) + "|END";
})()
