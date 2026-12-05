import pandas as pd, numpy as np, sys
from sklearn.linear_model import LogisticRegression
lg=lambda p: np.log(np.clip(p,.01,.99)/(1-np.clip(p,.01,.99)))
def ll(p,y): p=np.clip(p,0.01,0.99); return -(y*np.log(p)+(1-y)*np.log(1-p)).mean()
def bets(d, thr):
    evo=d.p_model*d.best_over-1; evu=(1-d.p_model)*d.best_under-1
    o=d[(evo>=thr)&(d.best_over<=6)].assign(ev=evo, side='o', pr=lambda x:x.best_over, win=lambda x:x.y==1)
    u=d[(evu>=thr)&(d.best_under<=6)].assign(ev=evu, side='u', pr=lambda x:x.best_under, win=lambda x:x.y==0)
    b=pd.concat([o,u]).sort_values('ev',ascending=False).drop_duplicates(['date_us','player','stat','side'])
    b['pl']=np.where(b.win,b.pr-1,-1.0); return b
def boot(b, n=2000):
    days=b.groupby('date_us').agg(p=('pl','sum'),k=('pl','size')); r=np.random.default_rng(0)
    s=[]; 
    for _ in range(n):
        i=r.integers(0,len(days),len(days)); s.append(days.p.values[i].sum()/days.k.values[i].sum())
    return np.percentile(s,[5,95])*100
for t in sys.argv[1:]:
    d=pd.read_csv(f'/home/claude/bu/code/out/{t}_props.csv'); d=d[d.actual.notna()&(d.actual!=d.line)].copy(); d['y']=(d.actual>d.line).astype(int)
    sl=LogisticRegression(C=1e6).fit(lg(d.p_model).values[:,None],d.y).coef_[0][0]
    h=d.date_us<20260115
    c=np.corrcoef(lg(d.p_model)-lg(d.p_cons), d.y-d.p_cons)[0,1]
    print(f"\n=== {t}: {len(d)} prop lines, {d.date_us.nunique()} dates")
    print(f"log-loss model {ll(d.p_model,d.y):.4f} | market {ll(d.p_cons,d.y):.4f} | gap {ll(d.p_model,d.y)-ll(d.p_cons,d.y):+.4f} "
          f"(1st half {ll(d.p_model[h],d.y[h])-ll(d.p_cons[h],d.y[h]):+.4f}, 2nd half {ll(d.p_model[~h],d.y[~h])-ll(d.p_cons[~h],d.y[~h]):+.4f}) slope {sl:.2f} corr(model-mkt, result-mkt) {c:+.3f}")
    for w in (0.1,0.25):
        b=d.p_cons+w*(d.p_model-d.p_cons); print(f"  blend {w}: {ll(b,d.y):.4f} ({ll(b,d.y)-ll(d.p_cons,d.y):+.4f})")
    pin=d[d.p_pin.notna()]
    print(f"  on Pinnacle-priced lines (n={len(pin)}): model {ll(pin.p_model,pin.y):.4f} pinnacle {ll(pin.p_pin,pin.y):.4f} consensus {ll(pin.p_cons,pin.y):.4f}")
    print("  by stat (model - market):", ' '.join(f"{s}:{ll(g.p_model,g.y)-ll(g.p_cons,g.y):+.4f}" for s,g in d.groupby('stat')))
    for thr in (0.05,0.08,0.15):
        b=bets(d,thr); lo,hi=boot(b)
        print(f"  pure EV>={thr:.0%}: {len(b)} bets, ROI {b.pl.mean()*100:+.1f}% (90% CI {lo:+.1f} to {hi:+.1f}) | "
              f"H1 {b[b.date_us<20260115].pl.mean()*100:+.1f}% H2 {b[b.date_us>=20260115].pl.mean()*100:+.1f}% | over {b[b.side=='o'].pl.mean()*100:+.1f}% ({(b.side=='o').sum()}) under {b[b.side=='u'].pl.mean()*100:+.1f}% ({(b.side=='u').sum()})")
    b=bets(d,0.08); print("  EV8% by stat:", ' '.join(f"{s}:{g.pl.mean()*100:+.1f}%({len(g)})" for s,g in b.groupby('stat')))
