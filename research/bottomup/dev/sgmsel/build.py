import pandas as pd, numpy as np, sys
sys.path.insert(0,'/home/claude/pat'); from nrm import norm
O='/home/claude/bu/code/out/'
J=pd.concat([pd.read_csv(O+f'{r}_joint.csv').assign(season=s) for r,s in (('ddc25','2024-25'),('v_imp2','2025-26'),('ddc27','2026-27'))])
P=pd.concat([pd.read_csv(O+f'{r}_players.csv').assign(season=s) for r,s in (('ddc25','2024-25'),('v_imp2','2025-26'),('ddc27','2026-27'))])
J['pn']=J.player.map(norm); P['pn']=P.player.map(norm)
J['d8']=J.date.astype(int); P['d8']=P.date.astype(int)
J=J.drop_duplicates(['d8','pn']); P=P.drop_duplicates(['d8','pn'])
X=J.merge(P[['d8','pn','exp_min','act_min','pts_proj','reb_proj','ast_proj','blk_proj']],on=['d8','pn'],how='left')
D=pd.read_pickle('/home/claude/dd/ddX.pkl'); D=D[D.mk=='DD'][['d8','pn','best','au_med','us_med','us_best','p']].rename(columns={'p':'pc_dd'})
X=X.merge(D,on=['d8','pn'],how='left')
X.to_pickle('X.pkl'); print(X.shape, X.season.value_counts().to_dict(), 'with DD price', X.best.notna().sum())
