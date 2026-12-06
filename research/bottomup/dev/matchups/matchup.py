import pandas as pd,numpy as np
B=pd.read_pickle('B.pkl'); X=pd.read_pickle('X.pkl')
B['pos3']=B.pos.replace({'PG':'G','SF':'F'})
B=B.sort_values(['d8','gid'])
# ---- team pace (prior games, this season)
G=B.drop_duplicates(['gid','team'])[['gid','d8','season','team','pace']]
G['tpace']=G.groupby(['season','team']).pace.transform(lambda s:s.shift().expanding().mean())
G['lg_pace']=G.groupby('season').pace.transform(lambda s:s.shift().expanding().mean())
B=B.merge(G[['gid','team','tpace','lg_pace']],on=['gid','team'],how='left')
B=B.merge(G[['gid','team','tpace']].rename(columns={'team':'opp','tpace':'opace'}),on=['gid','opp'],how='left')
B['game_pace_rel']=(B.tpace+B.opace)/2-B.lg_pace
# ---- defence vs position: what this opponent allowed per minute to this position, prior games this season, vs league
for s in ('pts','reb','ast','tpm'):
    B[s+'_pm']=B[s]/B['min'].clip(lower=1)
A=B.groupby(['season','d8','opp','pos3']).agg(**{f'{s}_a':(s,'sum') for s in ('pts','reb','ast','tpm')},min_a=('min','sum')).reset_index().sort_values('d8')
g=A.groupby(['season','opp','pos3'])
for s in ('pts','reb','ast','tpm','min'): A[f'c_{s}']=g[f'{s}_a'].transform(lambda x:x.shift().cumsum())
L=A.groupby(['season','d8','pos3'])[[f'{s}_a' for s in ('pts','reb','ast','tpm','min')]].sum().groupby(level=[0,2]).cumsum().shift(0)
for s in ('pts','reb','ast','tpm'): A[f'dvp_{s}']=(A[f'c_{s}']/A.c_min)
lg=A.groupby(['season','pos3'])[[f'{s}_a' for s in ('pts','reb','ast','tpm')]+['min_a']].sum()
for s in ('pts','reb','ast','tpm'):
    A[f'dvp_{s}']=A[f'dvp_{s}']/A.set_index(['season','pos3']).index.map(lambda k:lg.loc[k,f'{s}_a']/lg.loc[k,'min_a'])
A=A[A.c_min>=400]
B=B.merge(A[['season','d8','opp','pos3']+[f'dvp_{s}' for s in ('pts','reb','ast','tpm')]],on=['season','d8','opp','pos3'],how='left')
# ---- player vs this opponent: his per-minute stat in earlier games vs this team (any season) relative to his season-to-date rate
B=B.sort_values('d8')
for s in ('pts','reb','ast'):
    B[f'vs_{s}']=B.groupby(['pid','opp'])[f'{s}_pm'].transform(lambda x:x.shift().expanding().mean())
    B[f'own_{s}']=B.groupby(['season','pid'])[f'{s}_pm'].transform(lambda x:x.shift().expanding().mean())
    B[f'vsn']=B.groupby(['pid','opp']).cumcount()
    B[f'h2h_{s}']=B[f'vs_{s}']/B[f'own_{s}']
cols=['d8','pn','pos3','game_pace_rel','dvp_pts','dvp_reb','dvp_ast','dvp_tpm','h2h_pts','h2h_reb','h2h_ast','vsn']
X=X.drop(columns=[c for c in cols if c in X.columns and c not in('d8','pn')]).merge(B[cols].drop_duplicates(['d8','pn']),on=['d8','pn'],how='left')
X['dvp_pra']=(X.dvp_pts*2+X.dvp_reb+X.dvp_ast)/4; X['h2h_pra']=(X.h2h_pts*2+X.h2h_reb+X.h2h_ast)/4
X.to_pickle('Xm.pkl')
def qtest(stat,col,label,q=5):
    S=X[(X.stat==stat)&X[col].notna()].copy()
    S['q']=pd.qcut(S[col],q,labels=False,duplicates='drop')
    print(f"\n== {label} [{stat}] n={len(S)}")
    for k,Gq in S.groupby('q'):
        u=Gq[Gq.best_under<=6]; o=Gq[Gq.best_over<=6]
        pu=np.where(u.y==0,u.best_under-1,-1).mean()*100; po=np.where(o.y==1,o.best_over-1,-1).mean()*100
        by=' '.join(f"{s[2:]}:{(h.y-h.p_cons).mean()*100:+.1f}" for s,h in Gq.groupby('season'))
        print(f"  Q{k+1} {col} {Gq[col].mean():+.3f}  n={len(Gq):5d} vs market {(Gq.y-Gq.p_cons).mean()*100:+.1f}pp [{by}]  overs {po:+.1f}% unders {pu:+.1f}%")
for st in ('pts','reb','ast','pra','tpm'): qtest(st,'game_pace_rel','GAME PACE (both teams season pace vs league)')
for st in ('pts','reb','ast','tpm','pra'): qtest(st,'dvp_'+st,'DEFENCE VS POSITION (what this opponent allows to his position, per minute)')
for st in ('pts','reb','ast','pra'):
    X2=X[X.vsn>=2]; 
    S=X2[(X2.stat==st)&X2['h2h_'+st].notna()].copy(); S['q']=pd.qcut(S['h2h_'+st],5,labels=False,duplicates='drop')
    print(f"\n== PLAYER vs THIS TEAM (2+ earlier meetings) [{st}] n={len(S)}")
    for k,Gq in S.groupby('q'):
        by=' '.join(f"{s[2:]}:{(h.y-h.p_cons).mean()*100:+.1f}" for s,h in Gq.groupby('season'))
        print(f"  Q{k+1} ratio {Gq['h2h_'+st].mean():.2f} n={len(Gq):5d} vs market {(Gq.y-Gq.p_cons).mean()*100:+.1f}pp [{by}]")
