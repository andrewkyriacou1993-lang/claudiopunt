import pandas as pd,numpy as np
def prep(f,main=True):
    S=pd.read_csv(f); 
    if main: S=S.sort_values('n_books').drop_duplicates(['date_us','player','stat'],keep='last')
    S=S[S.actual.notna()&(S.actual!=S.line)&S.p_model.notna()].copy(); S['y']=(S.actual>S.line).astype(int)
    S['late']=(S.date_us%10000)<1000
    S['big']=((S.stat=='pts')&(S.line>20.5))|((S.stat=='tpm')&(S.line>2.5))|((S.stat=='pra')&(S.line>35.5))
    S['ev_u']=(1-S.p_model)*S.best_under-1; S['ev_o']=S.p_model*S.best_over-1
    S['pl_u']=np.where(S.y==0,S.best_under-1,-1.0); S['pl_o']=np.where(S.y==1,S.best_over-1,-1.0)
    return S
def r(g,c):
    return f"n={len(g):5d} {g[c].mean()*100:+5.1f}% ±{g[c].std()/np.sqrt(max(len(g),1))*100:.1f}"
for nm,f in (('2024-25','/home/claude/bu/code/out/h25_props.csv'),('2025-26','/home/claude/bu/code/out/v_imp_props.csv')):
    S=prep(f); S=S[(S.best_under<=6)|(S.best_over<=6)]
    print('=====',nm, 'lines',len(S))
    for late in (False,True):
        T=S[S.late==late]; ph='Jan-Apr' if late else 'Nov-Dec'
        u=T[T.best_under<=6]; o=T[T.best_over<=6]
        for e in (0.04,0.08,0.15):
            print(f"  {ph} EV>={e:.2f}: UNDERS big {r(u[u.big&(u.ev_u>=e)],'pl_u')} | other {r(u[~u.big&(u.ev_u>=e)],'pl_u')} || OVERS all {r(o[o.ev_o>=e],'pl_o')}")
