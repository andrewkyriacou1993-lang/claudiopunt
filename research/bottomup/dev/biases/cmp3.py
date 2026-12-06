import pandas as pd,numpy as np
exec(open('seg.py').read().split("S25=load")[0])
X=pd.read_csv('/home/claude/h25/props25.csv')
X=X[X.actual.notna()&(X.actual!=X.line)&X.p_cons.notna()].copy(); X['y']=(X.actual>X.line).astype(int)
X=X.merge(R,on=['d8','team'],how='left'); X['b2b']=X.rest.astype(str).str.contains('B2B')
S25=load('2025-26'); S27=load('2026-27')
keep=('all props','pts line 20.5-27.5','pts line 24.5+','pts line 27.5+','tpm line 2.5+','pra line 35.5+','reb line 4.5-8.5','team on B2B','reb/ast/pra on B2B','away player','big underdog +9','STACK: big line (pts>24.5|tpm>2.5|pra>35.5)')
for name,f in SEGS:
    if name not in keep: continue
    print('==',name)
    for nm,S in (('24-25',X),('25-26',S25),('26-27',S27)):
        for ph,m in (('Oct-Dec',S.d8%10000>=1000),('Jan-Apr',S.d8%10000<1000)):
            T=S[m]; r=seg(T,f(T))
            if r: print(f"   {nm} {ph}: n={r[0]:6d} bias {r[1]:+5.1f}pp overs {r[2]:+6.1f}% unders {r[3]:+6.1f}% ±{r[4]:.1f}")
X.to_pickle('/home/claude/h25/X25.pkl')
