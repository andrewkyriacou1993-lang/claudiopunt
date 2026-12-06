import pandas as pd, numpy as np
from scipy import stats
L=pd.read_csv('lines.csv',dtype={'date':str}); L['mo']=-L.sp_open; L['mc']=-L.sp_close
L['game']=L.away+'@'+L.home
G=pd.concat([pd.read_csv(f'/home/claude/bu/code/out/{t}_games.csv',dtype={'date':str}).assign(run=t) for t in ('pre25','pre26')])
D=G.merge(L,on=['date','game'],how='inner'); print('matched',len(D),'of',len(G))
# season-level total bias correction (model's totals drift): remove the model's mean total error vs open over PRIOR games only
D=D.sort_values('date'); D['tb']=(D.proj_total-D.tot_open).expanding().mean().shift(1).fillna(0)
D['mt']=D.proj_total-D.tb
def ats(res,line): r=res-line; return np.where(r>0,1.,np.where(r<0,0.,np.nan))
for nm,model,op,cl,res in (('spread',D.proj_margin,D.mo,D.mc,D.margin),('total',D.mt,D.tot_open,D.tot_close,D.total)):
    e=model-op; mv=cl-op
    r=stats.linregress(e,mv)
    print(f"\n{nm}: corr(model-open, close-open) {np.corrcoef(e,mv)[0,1]:+.3f} (slope {r.slope:+.3f}, p {r.pvalue:.3f}) | corr(model-close, result-close) {np.corrcoef(model-cl,res-cl)[0,1]:+.3f}")
    for k in (1,2,3,4,6):
        s=D[e.abs()>=k]; ee=e[e.abs()>=k]
        win=np.where(ee>0, ats(res[e.abs()>=k],op[e.abs()>=k]), ats(-res[e.abs()>=k],-op[e.abs()>=k]))
        clv=np.where(ee>0, (cl-op)[e.abs()>=k], -(cl-op)[e.abs()>=k])
        print(f"   |model-open|>={k}: n={len(s)} win at open {np.nanmean(win):.3f} | line moved our way {np.mean(clv>0):.0%}, against {np.mean(clv<0):.0%}, avg CLV {np.mean(clv):+.2f} pts")
