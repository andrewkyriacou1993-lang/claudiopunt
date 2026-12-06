import pandas as pd,numpy as np
from nrm import norm
E=0.08
rows=[]
for season,f in (('2024-25','/home/claude/bu/code/out/h25_props.csv'),('2025-26','/home/claude/bu/code/out/v_imp_props.csv')):
    S=pd.read_csv(f); S['season']=season
    S=S[S.actual.notna()&(S.actual!=S.line)&S.p_model.notna()].copy(); S['y']=(S.actual>S.line).astype(int)
    for side,pc,pm,win in (('Over','best_over',S.p_model,S.y==1),('Under','best_under',1-S.p_model,S.y==0)):
        T=S.assign(side=side,odds=S[pc],pm=pm,win=win)
        T['pmkt']=np.where(side=='Over',T.p_cons,1-T.p_cons)
        T['ev']=T.pm*T.odds-1
        rows.append(T[(T.ev>=E)&(T.odds<=6)])
X=pd.concat(rows).drop(columns=['team'],errors='ignore'); X['pl']=np.where(X.win,X.odds-1,-1.0); X['pn']=X.player.map(norm); X['d8']=X.date_us
B=pd.read_pickle('/home/claude/factors/B.pkl')
X=X.merge(B[['d8','pn','team','opp','is_home','home','away','wpct','opp_wpct','pts_avg','min_avg','gp','mates_out']].drop_duplicates(['d8','pn']),on=['d8','pn'],how='left')
L=pd.read_csv('/home/claude/bdb/work/lines.csv',dtype={'date':str}); L['d8']=L.date.astype(int)
X=X.merge(L[['d8','home','sp_close','tot_close','rest_h','rest_a']],on=['d8','home'],how='left')
X['tm_spread']=np.where(X.is_home==1,X.sp_close,-X.sp_close)
X['rest']=np.where(X.is_home==1,X.rest_h,X.rest_a)
print(len(X),'bets', X.groupby('season').size().to_dict(),'context merge',X.team.notna().mean().round(3),X.sp_close.notna().mean().round(3))
X.to_pickle('bets.pkl')
