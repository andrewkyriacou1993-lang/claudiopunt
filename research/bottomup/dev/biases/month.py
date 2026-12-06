import pandas as pd,numpy as np
exec(open('seg.py').read().split("S25=load")[0])
S=load('2025-26'); S['m']=S.d8//100
big=lambda X:((X.stat=='pts')&(X.line>24.5))|((X.stat=='tpm')&(X.line>2.5))|((X.stat=='pra')&(X.line>35.5))
for name,f in [('big lines',big),('pts 20.5+',lambda X:(X.stat=='pts')&(X.line>20.5)),('all props',lambda X:X.y>=0),('reb 4.5-8.5',lambda X:(X.stat=='reb')&(X.line>4.5)&(X.line<=8.5))]:
    print('==',name)
    for m,g in S.groupby('m'):
        r=seg(g,f(g))
        if r: print(f"  {m}: n={r[0]:5d} bias {r[1]:+5.1f}pp unders {r[3]:+5.1f}% ±{r[4]:.1f}  overs {r[2]:+5.1f}%")
# late season: does model see it?
g=S[(S.m>=202602)&big(S)]
print('late-season big lines: market p', g.p_cons.mean().round(3),' model p', g.p_model.mean().round(3),' actual', g.y.mean().round(3))
# who: playoff-ish? teams' late-season minutes
g2=S[(S.m>=202603)&(S.stat=='pts')&(S.line>20.5)]
print('Mar-Apr pts 20.5+: avg actual-line', (g2.actual-g2.line).mean().round(2), ' share actual<line-5', ((g2.actual<g2.line-5).mean()).round(3))
