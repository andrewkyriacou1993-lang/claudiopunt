import pandas as pd, numpy as np, sys
def ll(p,y): p=np.clip(p,0.01,0.99); return -(y*np.log(p)+(1-y)*np.log(1-p)).mean()
rows=[]
for t in ['base','w0','w05','w1']:
    d=pd.read_csv(f'out/{t}_props.csv'); d=d[d.actual.notna()&(d.actual!=d.line)].copy()
    d['y']=(d.actual>d.line).astype(int)
    q=d.p_cons; p=d.p_model
    r=dict(cfg=t,n=len(d),hit=d.y.mean(),mean_model=p.mean(),mean_mkt=q.mean(),ll_model=ll(p,d.y),ll_mkt=ll(q,d.y))
    for k in (0.1,0.2,0.3):
        r[f'll_blend{k}']=ll(q+k*(p-q),d.y)
    r['corr_gap']=np.corrcoef(p-q,d.y-q)[0,1]
    # betting: blend k=0.2, EV>=4% at best AU price, flat 1u
    for k,thr in ((0.2,0.04),(1.0,0.08)):
        b=q+k*(p-q)
        evo=b*d.best_over-1; evu=(1-b)*d.best_under-1
        o=d[(evo>=thr)&(d.best_over<=6)]; u=d[(evu>=thr)&(d.best_under<=6)]
        prof=np.r_[np.where(o.y==1,o.best_over-1,-1),np.where(u.y==0,u.best_under-1,-1)]
        r[f'bets_k{k}']=len(prof); r[f'roi_k{k}']=prof.mean() if len(prof) else np.nan
    rows.append(r)
R=pd.DataFrame(rows); pd.set_option('display.width',250); print(R.round(4).T.to_string())
# Pinnacle subset
for t in ['base','w05']:
    d=pd.read_csv(f'out/{t}_props.csv'); d=d[d.actual.notna()&(d.actual!=d.line)&d.p_pin.notna()].copy(); d['y']=(d.actual>d.line).astype(int)
    print(t,'pin subset n',len(d),'ll model %.4f pin %.4f cons %.4f blend0.2 %.4f'%(ll(d.p_model,d.y),ll(d.p_pin,d.y),ll(d.p_cons,d.y),ll(d.p_pin+0.2*(d.p_model-d.p_pin),d.y)))
