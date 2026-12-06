import pandas as pd,numpy as np
exec(open('seg.py').read().split("S25=load")[0])
S=load('2025-26'); S['m']=S.d8//100; S['late']=S.m>=202601
big=((S.stat=='pts')&(S.line>20.5))|((S.stat=='tpm')&(S.line>2.5))|((S.stat=='pra')&(S.line>35.5))
S['big']=big
S['pl_u']=np.where(S.y==0,S.best_under-1,-1.0); S['ok']=S.best_under.notna()&(S.best_under<=6)
S['ev_u']=(1-S.p_model)*S.best_under-1   # model EV on under
S['ev_u_mkt']=(1-S.p_cons)*S.best_under-1
def r(g): 
    g=g[g.ok]; return f"n={len(g):5d} ROI {g.pl_u.mean()*100:+5.1f}% ±{g.pl_u.std()/np.sqrt(len(g))*100:.1f}"
for late in (False,True):
    print('== Jan-Apr' if late else '== Oct-Dec')
    T=S[S.late==late]
    print('  blanket unders, big lines        ', r(T[T.big]))
    print('  blanket unders, other lines      ', r(T[~T.big]))
    for e in (0.0,0.04,0.08):
        print(f'  model under EV>={e:.2f}, big lines   ', r(T[T.big&(T.ev_u>=e)]), ' | other lines', r(T[~T.big&(T.ev_u>=e)]))
    print('  big lines where model does NOT like under (EV<0):', r(T[T.big&(T.ev_u<0)]))
