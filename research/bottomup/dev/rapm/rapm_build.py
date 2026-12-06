"""Two-sided lineup segments (both fives) from BigDataBall pbp -> segs_<tag>.csv.gz. Regular season only."""
import pandas as pd, numpy as np, sys
f, tag = sys.argv[1], sys.argv[2]
use = ['game_id','data_set','date','a1','a2','a3','a4','a5','h1','h2','h3','h4','h5','play_length','team','event_type','player','points','type','away_team','home_team']
hdr = pd.read_csv(f, nrows=0).columns
d = pd.read_csv(f, usecols=[c for c in use if c in hdr], low_memory=False)
if 'away_team' not in d.columns:
    pn = d.player.astype(str).str.split('/', n=1).str[-1]
    ina = pd.concat([d[c] == pn for c in ['a1','a2','a3','a4','a5']], axis=1).any(axis=1)
    inh = pd.concat([d[c] == pn for c in ['h1','h2','h3','h4','h5']], axis=1).any(axis=1)
    at = d[ina & d.team.notna()].groupby('game_id').team.agg(lambda s: s.mode().iat[0])
    ht = d[inh & d.team.notna()].groupby('game_id').team.agg(lambda s: s.mode().iat[0])
    d['away_team'] = d.game_id.map(at); d['home_team'] = d.game_id.map(ht)
d = d[~d.data_set.str.contains('Playoff|Play-In', case=False, na=False)].reset_index(drop=True)
def secs(s):
    try: h, m, x = str(s).split(':'); return int(h)*3600 + int(m)*60 + float(x)
    except Exception: return 0.0
d['dt'] = d.play_length.map(secs).clip(0, 400)
ev = d.event_type
for s, tc in (('a','away_team'), ('h','home_team')):
    own = d.team == d[tc]
    d[s+'_pts'] = d.points.fillna(0) * own
    d[s+'_poss'] = (((ev=='shot')|(ev=='heave')).astype(float) - ((ev=='rebound')&(d.type=='offensive')).astype(float)
                    + (ev=='turnover').astype(float) + 0.44*(ev=='free throw').astype(float)) * own
for s in 'ah':
    cols = [f'{s}{i}' for i in range(1,6)]
    d[s+'_five'] = ['|'.join(r) for r in np.sort(d[cols].fillna('').astype(object).values.astype(str), axis=1)]
key = d.game_id.astype(str) + '#' + d.a_five + '#' + d.h_five
d['seg'] = (key != key.shift()).cumsum()
S = d.groupby(['seg','game_id','date','away_team','home_team','a_five','h_five'], as_index=False)[['dt','a_pts','h_pts','a_poss','h_poss']].sum()
S = S[(S.dt > 0) | (S.a_poss + S.h_poss > 0)]
S.to_csv(f'/home/claude/bdb/work/segs_{tag}.csv.gz', index=False)
print(tag, len(S), 'segments', S.game_id.nunique(), 'games')
