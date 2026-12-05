import pandas as pd, numpy as np, sys
from sklearn.linear_model import LogisticRegression
lg=lambda p: np.log(np.clip(p,.01,.99)/(1-np.clip(p,.01,.99)))
def ll(p,y): p=np.clip(p,0.01,0.99); return -(y*np.log(p)+(1-y)*np.log(1-p)).mean()
for t in sys.argv[1:]:
    d=pd.read_csv(f'/home/claude/bu/code/out/{t}_props.csv'); d=d[d.actual.notna()&(d.actual!=d.line)].copy(); d['y']=(d.actual>d.line).astype(int)
    sl=LogisticRegression(C=1e6).fit(lg(d.p_model).values[:,None],d.y).coef_[0][0]
    h=np.where(d.date_us<20261121,1,2)
    b=d.p_cons+0.25*(d.p_model-d.p_cons)
    evo=d.p_model*d.best_over-1; evu=(1-d.p_model)*d.best_under-1
    o=d[(evo>=.08)&(d.best_over<=6)]; u=d[(evu>=.08)&(d.best_under<=6)]
    prof=np.r_[np.where(o.y==1,o.best_over-1,-1),np.where(u.y==0,u.best_under-1,-1)]
    st=' '.join(f"{s}:{ll(g.p_model,g.y):.4f}" for s,g in d.groupby('stat'))
    print(f"{t:10s} ll {ll(d.p_model,d.y):.4f} (h1 {ll(d.p_model[h==1],d.y[h==1]):.4f} h2 {ll(d.p_model[h==2],d.y[h==2]):.4f}) mkt {ll(d.p_cons,d.y):.4f} blend {ll(b,d.y):.4f} slope {sl:.2f} pure8% {len(prof)} {prof.mean()*100:+.1f}% | {st}")
