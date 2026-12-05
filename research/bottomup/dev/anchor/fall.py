import pandas as pd, numpy as np, unicodedata, re, sys
from sklearn.linear_model import LogisticRegression
def n(s): s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return re.sub(r'[^a-z]','',s)
lg=lambda p: np.log(np.clip(p,.01,.99)/(1-np.clip(p,.01,.99)))
def ll(p,y): p=np.clip(p,0.01,0.99); return -(y*np.log(p)+(1-y)*np.log(1-p)).mean()
B=pd.read_pickle('/home/claude/bu/code/cache/boxes.pkl'); B['k']=B.name.map(n); B=B.sort_values('date')
g=B.groupby('k')['min']
B['m5']=g.transform(lambda x:x.shift().rolling(5,min_periods=3).mean())
B['mseas']=B.groupby(['k','season'])['min'].transform(lambda x:x.shift().expanding().mean())
B['tr']=B.m5-B.mseas
for t in sys.argv[1:]:
    P=pd.read_csv(f'out/{t}_players.csv'); P['k']=P.player.map(n); P['date']=P.date.astype(str)
    P=P.merge(B[['k','date','tr']],on=['k','date'],how='left'); P['trb']=pd.cut(P.tr,[-50,-4,-1.5,1.5,4,50])
    print('==',t,'minutes / points bias by last-5 vs season minutes (played)')
    print(P.groupby('trb',observed=True).apply(lambda x: pd.Series(dict(n=len(x),min_bias=(x.exp_min-x.act_min).mean(),pts_bias=(x.pts_proj-x.pts_act).mean(),pts_per_min_bias=(x.pts_proj.sum()/x.exp_min.sum())/(x.pts_act.sum()/x.act_min.sum())-1))).round(3).to_string())
    d=pd.read_csv(f'out/{t}_props.csv'); d=d[d.actual.notna()&(d.actual!=d.line)].copy(); d['y']=(d.actual>d.line).astype(int)
    d['k']=d.player.map(n); d['date']=d.date_us.astype(str); d=d.merge(B[['k','date','tr']],on=['k','date'],how='left'); d['trb']=pd.cut(d.tr,[-50,-4,-1.5,1.5,4,50])
    def gw(x):
        m=LogisticRegression(C=1e6).fit(np.c_[lg(x.p_cons),lg(x.p_model)-lg(x.p_cons)],x.y); return m.coef_[0][1]
    print(d.groupby('trb',observed=True).apply(lambda x: pd.Series(dict(n=len(x),gap_weight=gw(x),ll_model=ll(x.p_model,x.y),ll_mkt=ll(x.p_cons,x.y),over_model=x.p_model.mean(),over_mkt=x.p_cons.mean(),hit=x.y.mean()))).round(4).to_string())
