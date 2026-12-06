import pandas as pd,numpy as np,sys
L=pd.read_csv('/home/claude/bdb/work/lines.csv',dtype={'date':str}); L['d8']=L.date.astype(int)
R=pd.concat([L[['d8','home','rest_h','sp_close','tot_close']].rename(columns={'home':'team','rest_h':'rest'}).assign(home=1,sp=lambda x:x.sp_close),
             L[['d8','away','rest_a','sp_close','tot_close']].rename(columns={'away':'team','rest_a':'rest'}).assign(home=0,sp=lambda x:-x.sp_close)])[['d8','team','rest','home','sp','tot_close']]
def load(season):
    if season=='2025-26':
        X=pd.read_csv('/home/claude/bu/code/out/v_imp_props.csv').rename(columns={'date_us':'d8'})
    else:
        X=pd.read_csv('props27.csv'); X['d8']=(pd.to_datetime(X.slate)-pd.Timedelta(days=1)).dt.strftime('%Y%m%d').astype(int)
        X=X.rename(columns={'tm':'team'}); X=X.sort_values('n_books').drop_duplicates(['d8','pn','stat'],keep='last')
    X=X[X.actual.notna()&(X.actual!=X.line)&X.p_cons.notna()].copy(); X['y']=(X.actual>X.line).astype(int)
    X=X.merge(R,on=['d8','team'],how='left'); X['b2b']=X.rest.astype(str).str.contains('B2B')
    return X
def seg(X,mask):
    S=X[mask]; n=len(S)
    if n<80: return None
    bias=(S.y-S.p_cons).mean()
    ok=S.best_under.notna()&(S.best_under<=6); pl=np.where(S.y==0,S.best_under-1,-1)[ok]
    oko=S.best_over.notna()&(S.best_over<=6); po=np.where(S.y==1,S.best_over-1,-1)[oko]
    se=pl.std()/np.sqrt(max(len(pl),1))
    return n,bias*100,po.mean()*100,pl.mean()*100,se*100
SEGS=[('all props',lambda X:X.y>=0),
 ('pts line 20.5-27.5',lambda X:(X.stat=='pts')&(X.line>20.5)&(X.line<=27.5)),
 ('pts line 27.5+',lambda X:(X.stat=='pts')&(X.line>27.5)),
 ('pts line 24.5+',lambda X:(X.stat=='pts')&(X.line>24.5)),
 ('tpm line 2.5+',lambda X:(X.stat=='tpm')&(X.line>2.5)),
 ('tpm line 1.5-2.5',lambda X:(X.stat=='tpm')&(X.line>1.5)&(X.line<=2.5)),
 ('reb line 4.5-8.5',lambda X:(X.stat=='reb')&(X.line>4.5)&(X.line<=8.5)),
 ('pra line 35.5+',lambda X:(X.stat=='pra')&(X.line>35.5)),
 ('team on B2B',lambda X:X.b2b==True),
 ('reb/ast/pra on B2B',lambda X:(X.b2b==True)&X.stat.isin(['reb','ast','pra'])),
 ('big underdog +9',lambda X:X.sp>=9),
 ('away player',lambda X:X.home==0),
 ('market under-fav (p<=0.40)',lambda X:X.p_cons<=0.4),
 ('STACK: big line (pts>24.5|tpm>2.5|pra>35.5)',lambda X:((X.stat=='pts')&(X.line>24.5))|((X.stat=='tpm')&(X.line>2.5))|((X.stat=='pra')&(X.line>35.5))),
 ('STACK: big line & (away|B2B|dog)',lambda X:(((X.stat=='pts')&(X.line>24.5))|((X.stat=='tpm')&(X.line>2.5))|((X.stat=='pra')&(X.line>35.5)))&((X.home==0)|(X.b2b==True)|(X.sp>=9))),
]
S25=load('2025-26'); S27=load('2026-27')
h=S25.d8<20260115
print(f"{'segment':46s} | {'2025-26 1st half':^30s} | {'2025-26 2nd half':^30s} | {'2026-27 so far':^30s}")
print(f"{'':46s} | {'n  bias  overs unders':^30s} |")
for name,f in SEGS:
    cells=[]
    for X in (S25[h],S25[~h],S27):
        r=seg(X,f(X)); cells.append('—' if r is None else f"{r[0]:5d} {r[1]:+4.1f}pp {r[2]:+5.1f}% {r[3]:+5.1f}%±{r[4]:.1f}")
    print(f"{name:46s} | "+" | ".join(f"{c:30s}" for c in cells))
print("rest merge rate 26-27:",S27.rest.notna().mean().round(2)," 25-26:",S25.rest.notna().mean().round(2))
