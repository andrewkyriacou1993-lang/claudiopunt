import pandas as pd,numpy as np,sys
exec(open('test_trk.py').read().split("X=pd.read_pickle")[0].replace("print(f'league","pass #"))
from nrm import norm
B=pd.read_pickle('/home/claude/pat/bets2.pkl')   # model picks EV8%+ both backtest seasons
B=B.merge(T[['d8','pn','ast_luck','reb_luck','p_Pas_MIN','gp']].rename(columns={'gp':'tgp'}),on=['d8','pn'],how='left')
for stat,col in (('ast','ast_luck'),('reb','reb_luck'),('pra','ast_luck')):
    S=B[(B.stat==stat)&B[col].notna()&(B.tgp>=10)].copy(); S['l']=S[col]*S.p_Pas_MIN
    q=S.l.quantile([.2,.8]).values
    S['agree']=np.where(((S.side=='Over')&(S.l>=q[1]))|((S.side=='Under')&(S.l<=q[0])),'luck agrees (top/bottom 20%)',
               np.where(((S.side=='Over')&(S.l<=q[0]))|((S.side=='Under')&(S.l>=q[1])),'luck disagrees','neutral'))
    print(f"\n== model picks on {stat} by {col}")
    t=S.groupby(['agree','season']).pl.agg(['size','mean']).unstack('season')
    a=S.groupby('agree').pl.agg(['size','mean'])
    for k in a.index: print(f"   {k:30s} n={int(a.loc[k,'size']):5d} ROI {a.loc[k,'mean']*100:+5.1f}% | "+" ".join(f"{s} {t.loc[k,('mean',s)]*100:+.1f}% ({int(t.loc[k,('size',s)])})" for s in ('2024-25','2025-26') if not np.isnan(t.loc[k,('size',s)])))
