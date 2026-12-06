import pandas as pd,numpy as np,itertools
exec(open('scan.py').read().split("rows=[]")[0])
conds=[(k,c,v) for k,c in F.items() for v in B[c].unique() if v not in ('nan','None')]
masks={}
for (k,c,v) in conds: masks[(k,v)]=(B[c]==v).values
pairs=[((k1,v1),(k2,v2)) for (k1,c1,v1),(k2,c2,v2) in itertools.combinations(conds,2) if k1!=k2]
s1=S1.values; s2=S2.values
def count(pl):
    n=0
    for key,m in list(masks.items()):
        n+=test(m,pl)
    for a,b in pairs:
        m=masks[a]&masks[b]
        if m.sum()<400: continue
        n+=test(m,pl)
    return n
def test(m,pl):
    a=pl[m&s1]; b=pl[m&s2]; p=pl[m]
    return int(len(a)>=200 and len(b)>=150 and a.mean()>0.03 and b.mean()>0.03 and p.mean()-2*p.std()/np.sqrt(len(p))>0)
#real=count(B.pl.values); print('real passing:',real)
rng=np.random.default_rng(1); sims=[]
for i in range(0):
    pl=B.pl.values.copy()
    for s in (s1,s2): idx=np.where(s)[0]; pl[idx]=rng.permutation(pl[idx])   # shuffle within season (keeps each season's average)
    sims.append(count(pl))
print('shuffled (no real filter effect), passing:',sims, 'mean',np.mean(sims))
def count2(pl,th):
    out=[]
    items=[(key,m) for key,m in masks.items()]+[((a,b),masks[a]&masks[b]) for a,b in pairs]
    for key,m in items:
        if m.sum()<400 and not isinstance(key[0],str): continue
        a=pl[m&s1]; b=pl[m&s2]; p=pl[m]
        if len(a)>=300 and len(b)>=150 and min(a.mean(),b.mean())>=th: out.append(key)
    return out
for th in (0.05,0.07,0.10):
    real=len(count2(B.pl.values,th)); sims=[]
    for i in range(5):
        pl=B.pl.values.copy()
        for s in (s1,s2): idx=np.where(s)[0]; pl[idx]=rng.permutation(pl[idx])
        sims.append(len(count2(pl,th)))
    print(f"min ROI >= {th*100:.0f}% in BOTH seasons (n>=300/150): real {real}, by chance {np.mean(sims):.1f} {sims}")
