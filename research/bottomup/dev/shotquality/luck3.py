import pandas as pd, numpy as np, unicodedata, re
def norm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s)
    s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return ' '.join(s.split())
G=pd.read_csv('x3_games.csv').sort_values(['name','d8'])
lg=G.tpm.sum()/G.tpa.sum()
feat=[]
for nm,g in G.groupby('name'):
    tpa=g.tpa.values; tpm=g.tpm.values; x=g.xtpm.values; d=g.d8.values
    ca,cm,cx=np.cumsum(tpa),np.cumsum(tpm),np.cumsum(x)
    for i in range(len(g)):
        if d[i]<20251020: continue
        j=i; lo=max(0,i-10)
        a_all=ca[i-1] if i else 0; m_all=cm[i-1] if i else 0; x_all=cx[i-1] if i else 0
        a10=tpa[lo:i].sum(); m10=tpm[lo:i].sum(); x10=x[lo:i].sum()
        pct_long=(m_all+lg*300)/(a_all+300)
        feat.append(dict(name=nm,d8=d[i],a10=a10,luck10=m10-a10*pct_long,xluck10=m10-x10,a_all=a_all,pct10=(m10+lg*20)/(a10+20)-pct_long))
F=pd.DataFrame(feat)
for tag in ('v_imp',):
    p=pd.read_csv(f'/home/claude/bu/code/out/{tag}_props.csv'); p=p[(p.stat=='tpm')&p.actual.notna()&(p.actual!=p.line)].copy()
    p['name']=p.player.map(norm); p['d8']=p.date_us
    p=p.merge(F,on=['name','d8'],how='inner'); p['y']=(p.actual>p.line).astype(int)
    p['r_mkt']=p.y-p.p_cons; p['r_model']=p.y-p.p_model
    print(tag,'n',len(p))
    for f in ('luck10','xluck10','pct10'):
        q=pd.qcut(p[f],5,duplicates='drop')
        print(f, 'corr vs market resid %+.3f, vs model resid %+.3f' % (np.corrcoef(p[f],p.r_mkt)[0,1],np.corrcoef(p[f],p.r_model)[0,1]))
        print(p.groupby(q,observed=True).agg(n=('y','size'),over_rate=('y','mean'),mkt=('p_cons','mean'),model=('p_model','mean')).round(3).to_string())

from sklearn.linear_model import LogisticRegression
lg_=lambda q: np.log(np.clip(q,.01,.99)/(1-np.clip(q,.01,.99)))
def ll(q,y): q=np.clip(q,.01,.99); return -(y*np.log(q)+(1-y)*np.log(1-q)).mean()
h1=p.d8<20260115
for f in ('luck10','xluck10'):
    Z=np.c_[lg_(p.p_model),p[f]]
    m=LogisticRegression(C=1e6).fit(Z[h1],p.y[h1]); pa=m.predict_proba(Z)[:,1]
    m0=LogisticRegression(C=1e6).fit(Z[h1][:,:1],p.y[h1]); p0=m0.predict_proba(Z[:,:1])[:,1]
    print(f, 'coef',m.coef_.round(3), 'H2 log-loss: recalibrated model %.4f, + luck %.4f, market %.4f'%(ll(p0[~h1],p.y[~h1]),ll(pa[~h1],p.y[~h1]),ll(p.p_cons[~h1],p.y[~h1])))
    for nm,q in (('model',p.p_model),('recal',p0),('recal+luck',pa)):
        evo=q*p.best_over-1; evu=(1-q)*p.best_under-1; t=~h1
        o=t&(evo>=.08)&(p.best_over<=6); u=t&(evu>=.08)&(p.best_under<=6)
        pl=np.r_[np.where(p.y[o]==1,p.best_over[o]-1,-1),np.where(p.y[u]==0,p.best_under[u]-1,-1)]
        print(f'   H2 EV8% {nm}: {len(pl)} bets ROI {pl.mean()*100:+.1f}%')
