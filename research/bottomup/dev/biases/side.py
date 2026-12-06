import pandas as pd,numpy as np
exec(open('seg.py').read().split("S25=load")[0])
S=load('2025-26'); S['late']=S.d8>=20260101
S['ev_o']=S.p_model*S.best_over-1; S['ev_u']=(1-S.p_model)*S.best_under-1
S['pl_o']=np.where(S.y==1,S.best_over-1,-1.0); S['pl_u']=np.where(S.y==0,S.best_under-1,-1.0)
for e in (0.04,0.08,0.15):
  for late in (False,True):
    o=S[(S.ev_o>=e)&(S.best_over<=6)]; u=S[(S.ev_u>=e)&(S.best_under<=6)]
    o=o[o.late==late]; u=u[u.late==late]
    print(f"EV>={e:.2f} {'Jan-Apr' if late else 'Oct-Dec'}: overs n={len(o):5d} ROI {o.pl_o.mean()*100:+5.1f}%   unders n={len(u):5d} ROI {u.pl_u.mean()*100:+5.1f}%")
T=pd.read_csv('/home/claude/claudiopunt/research/bottomup/bottomup_track.csv',dtype=str)
T=T[T.result.isin(['win','loss'])].copy(); T['odds']=T.odds.astype(float); T['ev']=T.ev_pct.astype(float)
T['pl']=np.where(T.result=='win',T.odds-1,-1); T=T[T.odds<=6]
print("\n2026-27 live record (all logged picks, flat 1u, odds<=6):")
for side,g in T.groupby('side'):
    for lo in (4,8,15):
        h=g[g.ev>=lo]; print(f"  {side:5s} EV>={lo:2d}%: n={len(h):5d} ROI {h.pl.mean()*100:+5.1f}%")
