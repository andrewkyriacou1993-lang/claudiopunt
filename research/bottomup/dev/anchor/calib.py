import pandas as pd, numpy as np, unicodedata, re, sys
from sklearn.linear_model import LogisticRegression
def n(s): s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return re.sub(r'[^a-z]','',s)
lg=lambda p: np.log(np.clip(p,.01,.99)/(1-np.clip(p,.01,.99)))
def ll(p,y): p=np.clip(p,0.01,0.99); return -(y*np.log(p)+(1-y)*np.log(1-p)).mean()
B=pd.read_pickle('cache/boxes.pkl'); B['k']=B.name.map(n); B=B.sort_values('date')
B['m5']=B.groupby('k')['min'].transform(lambda x:x.shift().rolling(5,min_periods=3).mean())
B['mseas']=B.groupby(['k','season'])['min'].transform(lambda x:x.shift().expanding().mean())
B['l1']=B.groupby('k')['min'].shift()
t=sys.argv[1]
d=pd.read_csv(f'out/{t}_props.csv'); d=d[d.actual.notna()&(d.actual!=d.line)].copy(); d['y']=(d.actual>d.line).astype(int)
d['k']=d.player.map(n); d['date']=d.date_us.astype(str); d=d.merge(B[['k','date','m5','mseas','l1']],on=['k','date'],how='left')
d['tr']=(d.m5-d.mseas).fillna(0).clip(-10,10); d['tr1']=(d.l1-d.mseas).fillna(0).clip(-15,15)
d['lp']=lg(d.p_model)
S=pd.get_dummies(d.stat,prefix='s',dtype=float)
def X(df,full):
    base=[df.lp.values]
    if full: base+= [df.tr.values, df.tr1.values, (df.lp*df.tr).values]
    return np.column_stack(base+[S.loc[df.index].values])
days=sorted(d.date_us.unique()); out={'raw':[],'cal_simple':[],'cal_trend':[],'mkt':[]}; ys=[]; idx=[]
for i,dt in enumerate(days):
    if i<7: continue
    tr=d[d.date_us<dt]; te=d[d.date_us==dt]
    for nm,full in (('cal_simple',False),('cal_trend',True)):
        m=LogisticRegression(C=1.0,max_iter=500).fit(X(tr,full),tr.y); out[nm].append(m.predict_proba(X(te,full))[:,1])
    out['raw'].append(te.p_model.values); out['mkt'].append(te.p_cons.values); ys.append(te.y.values); idx.append(te.index.values)
y=np.concatenate(ys); I=np.concatenate(idx); E=d.loc[I].copy()
for k,v in out.items(): E[k]=np.concatenate(v)
h=E.date_us<E.date_us.median()
for k in out: print(f'{k:11s} ll {ll(E[k],E.y):.4f}  (h1 {ll(E[k][h],E.y[h]):.4f} h2 {ll(E[k][~h],E.y[~h]):.4f})')
for k in ('cal_trend',):
    evo=E[k]*E.best_over-1; evu=(1-E[k])*E.best_under-1
    for thr in (.04,.08):
        o=E[(evo>=thr)&(E.best_over<=6)]; u=E[(evu>=thr)&(E.best_under<=6)]
        prof=np.r_[np.where(o.y==1,o.best_over-1,-1),np.where(u.y==0,u.best_under-1,-1)]
        print(k,'EV>=',thr,len(prof),'bets ROI %+.1f%%'%(prof.mean()*100))
    evo=E.raw*E.best_over-1; evu=(1-E.raw)*E.best_under-1
    o=E[(evo>=.08)&(E.best_over<=6)]; u=E[(evu>=.08)&(E.best_under<=6)]; prof=np.r_[np.where(o.y==1,o.best_over-1,-1),np.where(u.y==0,u.best_under-1,-1)]
    print('raw EV>=0.08 same days',len(prof),'%+.1f%%'%(prof.mean()*100))
E.to_csv(f'out/{t}_cal.csv',index=False)
