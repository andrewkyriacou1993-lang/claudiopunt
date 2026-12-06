import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/pat'); from nrm import norm
T=pd.read_csv('trk.psv',sep='|'); T['pn']=T.name.map(norm); T['d8']=T.date.str.replace('-','').astype(int)
T=T.drop_duplicates(['d8','pid'])
T['season']=np.where(T.d8<20250701,'2024-25',np.where(T.d8<20260701,'2025-26','2026-27'))
T=T[T.Pas_MIN>0].sort_values('d8')
g=T.groupby(['season','pid'])
def prior(col,hl=15):   # exp-weighted prior sum (shifted) -> rate per minute
    return g[col].transform(lambda s:s.shift().ewm(halflife=hl,min_periods=1).mean())
for c in ['Pas_MIN','Pas_AST','Pas_POTENTIAL_AST','Reb_REB','Reb_REB_CHANCES','Pos_TOUCHES','Pas_PASSES_MADE']: T['p_'+c]=prior(c)
T['gp']=g.cumcount()
# league conversion rates (season-to-date, simple)
conv_a=(T.Pas_AST.sum()/T.Pas_POTENTIAL_AST.sum()); conv_r=T.Reb_REB.sum()/T.Reb_REB_CHANCES.sum()
print(f'league assist conversion {conv_a:.3f}, rebound conversion {conv_r:.3f}')
# luck per minute: expected from chances minus actual (positive = unlucky -> expect more)
T['ast_luck']=(T.p_Pas_POTENTIAL_AST*conv_a - T.p_Pas_AST)/T.p_Pas_MIN
T['reb_luck']=(T.p_Reb_REB_CHANCES*conv_r - T.p_Reb_REB)/T.p_Pas_MIN
T['touch_trend']=g.Pos_TOUCHES.transform(lambda s:s.shift().rolling(5,min_periods=3).mean())/T.p_Pos_TOUCHES
X=pd.read_pickle('/home/claude/factors/X.pkl')
X=X.merge(T[['d8','pn','ast_luck','reb_luck','touch_trend','gp','p_Pas_MIN']].rename(columns={'gp':'tgp'}),on=['d8','pn'],how='left')
X=X[X.tgp>=10]
print('props with tracking history:',len(X),X.groupby('season').size().to_dict())
def test(stat,col,label):
    S=X[(X.stat==stat)&X[col].notna()].copy()
    S['luckmin']=S[col]*S.p_Pas_MIN    # per-game size of the luck
    S['q']=pd.qcut(S.luckmin,5,labels=['Q1 lucky','Q2','Q3','Q4','Q5 unlucky'] if 'luck' in col else ['Q1 falling','Q2','Q3','Q4','Q5 rising'])
    print(f"\n== {label} ({stat}, n={len(S)})")
    for q,G in S.groupby('q',observed=True):
        u=G[G.best_under<=6]; o=G[G.best_over<=6]
        pu=np.where(u.y==0,u.best_under-1,-1).mean()*100; po=np.where(o.y==1,o.best_over-1,-1).mean()*100
        by=' '.join(f"{s}:{(h.y-h.p_cons).mean()*100:+.1f}" for s,h in G.groupby('season'))
        print(f"  {q:11s} n={len(G):5d} avg {G.luckmin.mean():+.2f}/game  over-rate vs market {(G.y-G.p_cons).mean()*100:+.1f}pp [{by}]  overs {po:+.1f}%  unders {pu:+.1f}%")
test('ast','ast_luck','assist luck: potential assists x league conversion minus actual assists')
test('reb','reb_luck','rebound luck: rebound chances x league conversion minus actual rebounds')
test('pts','touch_trend','touch trend: last 5 games touches vs season')
test('pra','touch_trend','touch trend (PRA)')
