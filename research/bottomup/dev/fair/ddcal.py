import pandas as pd, numpy as np, json
from sklearn.linear_model import LogisticRegression
lg=lambda q: np.log(np.clip(q,.002,.998)/(1-np.clip(q,.002,.998)))
def ll(q,y): q=np.clip(q,.002,.998); return -(y*np.log(q)+(1-y)*np.log(1-q)).mean()
S={}
for tag,lab in (('ddc25','2024-25'),('ddc','2025-26'),('ddc27','2026-27')):
    try: d=pd.read_csv(f'/home/claude/bu/code/out/{tag}_joint.csv'); S[lab]=d[d.kind=='dd']
    except FileNotFoundError: pass
fit=S['2025-26']; out={}
for k,nm in (('','DD (any two)'),('_pr','10+ pts & 10+ reb'),('_pa','10+ pts & 10+ ast'),('_ra','10+ reb & 10+ ast'),('_td','TD')):
    pc='p'+k if k else 'p'; yc='y'+k if k else 'y'
    if k=='_td': pc,yc='p_td','y_td'
    m=LogisticRegression(C=1e6).fit(lg(fit[pc]).values[:,None],fit[yc]); a,b=m.coef_[0][0],m.intercept_[0]
    out[pc]=(round(a,3),round(b,3))
    print(f"\n== {nm}: calibration fitted on 2025-26: logit -> {a:.2f} x logit {b:+.2f}")
    for lab,d in S.items():
        cal=1/(1+np.exp(-(a*lg(d[pc])+b)))
        ma=LogisticRegression(C=1e6).fit(lg(d[pc]).values[:,None],d[yc])
        print(f"  {lab}: n={len(d)} rate {d[yc].mean():.3f} | raw mean {d[pc].mean():.3f} ll {ll(d[pc],d[yc]):.4f} | calibrated mean {cal.mean():.3f} ll {ll(cal,d[yc]):.4f} | constant ll {ll(np.full(len(d),d[yc].mean()),d[yc]):.4f} | own-season fit {ma.coef_[0][0]:.2f}x{ma.intercept_[0]:+.2f}")
        b2=pd.cut(cal,[0,.02,.05,.1,.2,.35,.5,.7,1]); t=pd.DataFrame({'p':cal,'y':d[yc].values})
        g=t.groupby(b2,observed=True).agg(n=('y','size'),model=('p','mean'),actual=('y','mean'))
        print('     buckets (calibrated): '+' | '.join(f"{r.model:.2f}->{r.actual:.2f} ({r.n})" for r in g.itertuples() if r.n>=20))
json.dump(out,open('/home/claude/val/work/ddcal.json','w')); print(out)
