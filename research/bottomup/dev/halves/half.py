import pandas as pd, numpy as np, re
from numpy.linalg import lstsq
F={2025:'Past Seasons/2024-2025_NBA_Box_Score_Team-Stats.xlsx',2026:'Past Seasons/2025-2026_NBA_Box_Score_Team-Stats.xlsx',2027:'Current Season/12-04-2026-nba-season-team-feed (1).xlsx'}
def val(x):
    s=str(x).strip().lower(); m=re.match(r'^([+-]?\d+(?:\.\d+)?)\s*([ou])?',s)
    if s in ('pk','pick'): return 0.0,'sp'
    if not m: return None,None
    return float(m.group(1)),('tot' if m.group(2) else 'sp')
R=[]
for s,f in F.items():
    X=pd.read_excel('/home/claude/bdb/'+f); X.columns=[re.sub(r'\s+',' ',str(c)).strip() for c in X.columns]
    X=X[~X['BIGDATABALL DATASET'].str.contains('Playoff|Play-In',na=False)]
    for gid,G in X.groupby('GAME-ID'):
        if len(G)!=2 or (G['VENUE (R/H/N)']=='H').sum()!=1: continue
        h=G[G['VENUE (R/H/N)']=='H'].iloc[0]; a=G[G['VENUE (R/H/N)']!='H'].iloc[0]
        sp2=tot2=None
        for row,sign in ((h,1),(a,-1)):
            v,t=val(row['HALFTIME'])
            if t=='sp': sp2=v*sign
            elif t=='tot': tot2=v
        R.append(dict(season=s,gid=gid,h1h=h['1Q']+h['2Q'],h1a=a['1Q']+a['2Q'],h2h=h['3Q']+h['4Q'],h2a=a['3Q']+a['4Q'],
                      sp_close=float(h['CLOSING SPREAD']),tot_close=float(h['CLOSING TOTAL']),sp2=sp2,tot2=tot2))
D=pd.DataFrame(R).dropna(subset=['tot2','sp2'])
D=D[(D.tot2>80)&(D.tot2<160)]
D['t2']=D.h2h+D.h2a; D['m2']=D.h2h-D.h2a; D['t1']=D.h1h+D.h1a; D['m1']=D.h1h-D.h1a
print(len(D),'games with second-half lines', D.groupby('season').size().to_dict())
# 2H total: does the pregame view or the 1H score explain results beyond the 2H line?
for lab,S in D.groupby('season'):
    X=np.c_[np.ones(len(S)), S.tot2, S.tot_close/2, S.t1]; b=lstsq(X,S.t2,rcond=None)[0]
    Xs=np.c_[np.ones(len(S)), -S.sp2, -S.sp_close/2, S.m1]; c=lstsq(Xs,S.m2,rcond=None)[0]
    print(f"{lab}: 2H total = {b[0]:.1f} + {b[1]:.2f} x 2H line + {b[2]:.2f} x pregame total/2 + {b[3]:.2f} x 1H points | 2H margin = {c[1]:.2f} x line + {c[2]:.2f} x pregame/2 + {c[3]:.2f} x 1H margin")
# simple betting test: when 2H line is far from pregame total/2 (market chasing 1H pace), bet back toward pregame
for th in (3,5,7):
    S=D.copy(); gap=S.tot2-S.tot_close/2
    pick=np.where(gap>=th,'under',np.where(gap<=-th,'over',''))
    res=np.where(S.t2>S.tot2,'over',np.where(S.t2<S.tot2,'under','push'))
    m=(pick!='')&(res!='push'); w=(pick==res)[m]
    print(f"2H total {th}+ pts from pregame/2 -> bet back toward pregame: n={m.sum()} win {w.mean():.3f}  (by season: "+', '.join(f"{s}:{(pick==res)[m&(S.season==s)].mean():.3f}/{(m&(S.season==s)).sum()}" for s in (2025,2026,2027))+')')
    g2=-S.sp2-(-S.sp_close/2); pk=np.where(g2>=th/2,'away',np.where(g2<=-th/2,'home',''))   # home 2H line more favourable to home than pregame/2 -> bet away
    rs=np.where(S.m2+S.sp2>0,'home',np.where(S.m2+S.sp2<0,'away','push')); mm=(pk!='')&(rs!='push')
    print(f"   2H spread {th/2}+ pts from pregame/2 -> bet back toward pregame: n={mm.sum()} win {(pk==rs)[mm].mean():.3f}")

print("\n--- spreads, cleaned (|2H spread| < 20) ---")
S=D[D.sp2.abs()<20].copy()
S['g2']=(S.sp_close/2)-S.sp2          # >0: 2H line gives home more than pregame/2 does
S['rs']=np.where(S.m2+S.sp2>0,'home',np.where(S.m2+S.sp2<0,'away','push'))
for th in (1.5,2.5,3.5,5):
    pk=np.where(S.g2>=th,'away',np.where(S.g2<=-th,'home',''))
    mm=(pk!='')&(S.rs!='push')
    by=', '.join(f"{s}: {(pk==S.rs)[mm&(S.season==s)].mean():.3f} ({(mm&(S.season==s)).sum()})" for s in (2025,2026,2027))
    # which side: leader at half or trailer?
    lead_side=np.where(S.m1>0,'home',np.where(S.m1<0,'away',''))
    on_trailer=((pk!='')&(lead_side!='')&(pk!=lead_side))[mm].mean()
    print(f"gap {th}+: n={mm.sum()} win {(pk==S.rs)[mm].mean():.3f} | {by} | bets on the team trailing at half {on_trailer:.0%}")
# plain rule: back the team trailing at half on the 2H spread
lead=np.where(S.m1>0,'home',np.where(S.m1<0,'away',''))
for th in (1,6,10,15):
    tr=np.where(S.m1>=th,'away',np.where(S.m1<=-th,'home',''))
    mm=(tr!='')&(S.rs!='push'); print(f"back the team trailing by {th}+ at half: n={mm.sum()} win {(tr==S.rs)[mm].mean():.3f}  ("+', '.join(f"{s}: {(tr==S.rs)[mm&(S.season==s)].mean():.3f}" for s in (2025,2026,2027))+")")
