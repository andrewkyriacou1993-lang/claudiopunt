#!/usr/bin/env python3
"""Official NBA injury report (the league's PDF, republished every 15 minutes) -> statuses, and what changed.

  python3 nba_injury.py parse <report.pdf> <out.csv>          one report -> csv (report_et, game_date, matchup, team, player, status, reason)
  python3 nba_injury.py b64 <collector output file> <out_dir>  collect_nbainjury.js output (B64|<name>|<base64>|END) -> <out_dir>/<name>.pdf + .csv
  python3 nba_injury.py diff <older.csv> <newer.csv>           status changes, one line each: EVENT|matchup|team|player|old|new

Team is the B-Ref code the models use (BRK, CHO, PHO ...); player is "First Last" (the PDF writes "Last, First").
Statuses: Out, Doubtful, Questionable, Probable, Available; a team that has not filed yet is one row with status NOT_SUBMITTED.
"""
import csv, os, re, subprocess, sys

TEAM = {"Atlanta Hawks": "ATL", "Boston Celtics": "BOS", "Brooklyn Nets": "BRK", "Charlotte Hornets": "CHO", "Chicago Bulls": "CHI",
        "Cleveland Cavaliers": "CLE", "Dallas Mavericks": "DAL", "Denver Nuggets": "DEN", "Detroit Pistons": "DET",
        "Golden State Warriors": "GSW", "Houston Rockets": "HOU", "Indiana Pacers": "IND", "LA Clippers": "LAC",
        "Los Angeles Clippers": "LAC", "Los Angeles Lakers": "LAL", "Memphis Grizzlies": "MEM", "Miami Heat": "MIA",
        "Milwaukee Bucks": "MIL", "Minnesota Timberwolves": "MIN", "New Orleans Pelicans": "NOP", "New York Knicks": "NYK",
        "Oklahoma City Thunder": "OKC", "Orlando Magic": "ORL", "Philadelphia 76ers": "PHI", "Phoenix Suns": "PHO",
        "Portland Trail Blazers": "POR", "Sacramento Kings": "SAC", "San Antonio Spurs": "SAS", "Toronto Raptors": "TOR",
        "Utah Jazz": "UTA", "Washington Wizards": "WAS"}
CODE_FIX = {"BKN": "BRK", "CHA": "CHO", "PHX": "PHO", "GS": "GSW", "NO": "NOP", "NY": "NYK", "SA": "SAS", "UTAH": "UTA", "WSH": "WAS"}
STATUSES = ("Out", "Doubtful", "Questionable", "Probable", "Available")
COLS = ["report_et", "game_date", "matchup", "team", "player", "status", "reason"]


def text_of(pdf):
    try:
        return subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    except Exception:
        import pdfplumber
        with pdfplumber.open(pdf) as p:
            return "\n".join((pg.extract_text(layout=True) or "") for pg in p.pages)


def first_last(name):
    name = name.strip()
    if "," in name:
        last, first = [x.strip() for x in name.split(",", 1)]
        return f"{first} {last}".strip()
    return name


def matchup_code(m):
    a, h = m.split("@")
    return f"{CODE_FIX.get(a, a)}@{CODE_FIX.get(h, h)}"


def parse(pdf):
    """Word positions (pdfplumber): the column x-ranges come from the header row and hold on every page, while the
    report's pages after the first repeat no header."""
    import pdfplumber
    names = ["Game Date", "Game Time", "Matchup", "Team", "Player Name", "Current Status", "Reason"]
    rows, xs = [], None
    gdate = matchup = team = ""; report_et = ""
    with pdfplumber.open(pdf) as doc:
        for page in doc.pages:
            words = page.extract_words(x_tolerance=1)
            lines = {}
            for w in words:
                lines.setdefault(round(w["top"] / 3), []).append(w)
            for key in sorted(lines):
                ws = sorted(lines[key], key=lambda w: w["x0"])
                text = " ".join(w["text"] for w in ws)
                m = re.search(r"Injury Report:\s*(\d\d/\d\d/\d\d\s+\d{1,2}:\d\d\s*[AP]M)", text)
                if m: report_et = m.group(1); continue
                if "Player" in text and "Status" in text and "Matchup" in text:
                    pos = []
                    for nm in names:
                        first = nm.split()[0]
                        cand = [w["x0"] for w in ws if w["text"] == first]
                        if nm == "Game Time": cand = [w["x0"] for i, w in enumerate(ws) if w["text"] == "Game" and i + 1 < len(ws) and ws[i + 1]["text"] == "Time"]
                        if nm == "Game Date": cand = [w["x0"] for i, w in enumerate(ws) if w["text"] == "Game" and i + 1 < len(ws) and ws[i + 1]["text"] == "Date"]
                        pos.append(min(cand) if cand else None)
                    if None not in pos: xs = pos
                    continue
                if xs is None or text.startswith("Page "): continue
                col = {nm: [] for nm in names}
                for w in ws:
                    i = max([k for k, x in enumerate(xs) if w["x0"] >= x - 4] or [0])
                    col[names[i]].append(w["text"])
                c = {k: " ".join(v) for k, v in col.items()}
                if re.search(r"\d\d/\d\d/\d{4}", c["Game Date"]): gdate = re.search(r"\d\d/\d\d/\d{4}", c["Game Date"]).group(0)
                mm = re.search(r"\b([A-Z]{2,4}@[A-Z]{2,4})\b", c["Matchup"] + " " + c["Game Time"])
                if mm: matchup = matchup_code(mm.group(1))
                for full, code in TEAM.items():
                    if full in c["Team"] or full in text: team = code; break
                if "NOT YET SUBMITTED" in text.upper():
                    rows.append(dict(report_et=report_et, game_date=gdate, matchup=matchup, team=team, player="", status="NOT_SUBMITTED", reason=""))
                    continue
                st = next((s for s in STATUSES if s in c["Current Status"].split()), None)
                if not st or not c["Player Name"].strip(): continue
                rows.append(dict(report_et=report_et, game_date=gdate, matchup=matchup, team=team, player=first_last(c["Player Name"]),
                                 status=st, reason=c["Reason"]))
    return rows


def write(rows, out):
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def diff(old, new):
    o = {(r["team"], r["player"]): r for r in old if r["player"]}
    n = {(r["team"], r["player"]): r for r in new if r["player"]}
    out = []
    for k, r in n.items():
        was = o.get(k, {}).get("status", "not listed")
        if was != r["status"]:
            out.append(f"EVENT|{r['matchup']}|{r['team']}|{r['player']}|{was}|{r['status']}")
    for k, r in o.items():
        if k not in n:
            out.append(f"EVENT|{r['matchup']}|{r['team']}|{r['player']}|{r['status']}|not listed")
    return out


def main():
    cmd = sys.argv[1]
    if cmd == "parse":
        rows = parse(sys.argv[2]); write(rows, sys.argv[3])
        print(f"parsed {len(rows)} rows ({sum(r['status'] == 'Out' for r in rows)} out, "
              f"{sum(r['status'] in ('Questionable', 'Doubtful') for r in rows)} questionable/doubtful, "
              f"{sum(r['status'] == 'NOT_SUBMITTED' for r in rows)} teams not yet submitted) from report {rows[0]['report_et'] if rows else '?'}")
    elif cmd == "b64":
        import base64
        s = open(sys.argv[2], encoding="utf-8", errors="replace").read()
        m = re.search(r"B64\|([A-Za-z0-9_.\-]+)\|([A-Za-z0-9+/=]+)\|END", s)
        if not m: sys.exit("no B64|name|data|END block found")
        os.makedirs(sys.argv[3], exist_ok=True)
        name = m.group(1).removesuffix(".pdf")
        pdf = os.path.join(sys.argv[3], name + ".pdf"); open(pdf, "wb").write(base64.b64decode(m.group(2)))
        rows = parse(pdf); write(rows, os.path.join(sys.argv[3], name + ".csv"))
        print(os.path.join(sys.argv[3], name + ".csv"), len(rows))
    elif cmd == "diff":
        for ln in diff(read(sys.argv[2]), read(sys.argv[3])): print(ln)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
