import pandas as pd, numpy as np, re, unicodedata
AU={"sportsbet","pointsbetau","ladbrokes_au","neds","tab","betr_au","dabble_au","betright","unibet","playup"}
def norm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s)
    s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return ' '.join(s.split())
P=pd.read_pickle('props.pkl'); P=P[P.p.notna()]
K=['us','game','player','stat','line']
def ref(df):
    pin=df[df.book=='pinnacle'].groupby(K).p.first().rename('pin')
    us=df[~df.book.isin(AU|{'pinnacle'})].groupby(K).p.agg(['median','size']).rename(columns={'median':'usmed','size':'n_us'})
    r=pd.concat([pin,us],axis=1); r['fair']=r.pin.fillna(r.usmed.where(r.n_us>=2)); r['src']=np.where(r.pin.notna(),'pin','us')
    return r
M=P[P.kind=='morning']; C=P[P.kind=='close']
RM=ref(M); RC=ref(C)
# results
bx=pd.read_pickle('/home/claude/bu/code/cache/boxes.pkl'); bx=bx[bx.date>='20261101']
bx['player']=bx.name.map(norm); bx['pra']=bx.pts+bx.reb+bx.ast
act=bx.melt(id_vars=['date','player'],value_vars=['pts','reb','ast','tpm','pra','stl','blk'],var_name='stat',value_name='act').rename(columns={'date':'us'})
act=act.drop_duplicates(['us','player','stat']).set_index(['us','player','stat']).act
def addres(df):
    df=df.copy(); a=act.reindex(pd.MultiIndex.from_arrays([df.us,df.player,df.stat])).values; df['act']=a
    df=df[df.act.notna()&(df.act!=df.line)]; df['y']=(df.act>df.line).astype(int); return df
# 1. movement: fair morning->close vs AU book morning->close (same line)
au_m=M[M.book.isin(AU)].set_index(K+['book']).p.rename('au_m'); au_c=C[C.book.isin(AU)].set_index(K+['book']).p.rename('au_c')
J=pd.concat([au_m,au_c],axis=1).dropna().reset_index()
J=J.join(RM.fair.rename('f_m'),on=K).join(RC.fair.rename('f_c'),on=K).dropna()
J['dF']=J.f_c-J.f_m; J['dA']=J.au_c-J.au_m
print(f"== 1. moves, {len(J)} AU book-lines seen at both snapshots (~4h and ~10min before tip) ==")
print(f"fair moved >=3pp on {np.mean(J.dF.abs()>=.03):.0%}; slope of AU move on fair move {np.polyfit(J.dF,J.dA,1)[0]:.2f} (1.0 = follows fully)")
big=J[J.dF.abs()>=.03]
print(f"when fair moved >=3pp (n={len(big)}): AU moved same way {np.mean(np.sign(big.dA)==np.sign(big.dF)):.0%}, didn't move {np.mean(big.dA.abs()<.005):.0%}; avg AU move as share of fair move {np.median(big.dA/big.dF):.2f}")
print("by book (slope, n):", ', '.join(f"{b} {np.polyfit(g.dF,g.dA,1)[0]:.2f} ({len(g)})" for b,g in J.groupby('book') if len(g)>200))
print(f"gap AU vs fair at morning {np.abs(J.au_m-J.f_m).mean()*100:.1f}pp, at close {np.abs(J.au_c-J.f_c).mean()*100:.1f}pp")
# 2/3. betting AU price vs fair
def bets(S,R,label,Rc=None):
    X=S[S.book.isin(AU)].join(R.fair,on=K).dropna(subset=['fair'])
    X['evo']=X.fair*X.o-1; X['evu']=(1-X.fair)*X.u-1
    o=X[(X.evo>0)&(X.o<=6)].assign(ev=lambda x:x.evo,side='over',pr=lambda x:x.o)
    u=X[(X.evu>0)&(X.u<=6)].assign(ev=lambda x:x.evu,side='under',pr=lambda x:x.u)
    b=pd.concat([o,u]).sort_values('ev',ascending=False).drop_duplicates(K+['side'])
    if Rc is not None:
        b=b.join(Rc.fair.rename('fc'),on=K); b['clv']=np.where(b.side=='over',b.fc*b.pr-1,(1-b.fc)*b.pr-1)
    b=addres(b); b['pl']=np.where((b.side=='over')==(b.y==1),b.pr-1,-1.)
    print(f"\n== {label} ==")
    for t in (0.0,0.02,0.04,0.07,0.10):
        s=b[b.ev>=t]
        extra=f" | CLV vs close fair {s.clv.mean()*100:+.1f}% (n={s.clv.notna().sum()})" if Rc is not None else ''
        print(f"  EV vs fair >= {t:.0%}: {len(s)} bets, ROI {s.pl.mean()*100:+.1f}%, mean EV {s.ev.mean()*100:.1f}%{extra}")
    return b
bm=bets(M,RM,'2. bet AU at ~4h before tip when its price beats the sharp/US fair price',RC)
bc=bets(C,RC,'3. bet AU at ~10 min before tip when its price beats the sharp/US fair price')
print('\nby book (morning, EV>=4%):', ', '.join(f"{k} {g.pl.mean()*100:+.1f}% ({len(g)})" for k,g in bm[bm.ev>=.04].groupby('book') if len(g)>=40))
print('fair source (morning EV>=4%):', ', '.join(f"{k} {g.pl.mean()*100:+.1f}% ({len(g)})" for k,g in bm[bm.ev>=.04].join(RM.src,on=K).groupby('src')))

mp=pd.read_csv('/home/claude/bu/code/out/'+__import__('os').environ.get('MP','ps1')+'_props.csv'); mp['player']=mp.player.map(norm); mp['us']=mp.date_us.astype(str)
mp=mp.drop_duplicates(['us','player','stat','line']).set_index(['us','player','stat','line']).p_model
for nm,b in (('morning',bm),('close',bc)):
    b=b.join(mp,on=['us','player','stat','line']).dropna(subset=['p_model'])
    agree=np.where(b.side=='over',b.p_model>b.fair,b.p_model<b.fair)
    print(f"{nm}: AU beats fair AND model agrees: {agree.sum()} bets ROI {b.pl[agree].mean()*100:+.1f}% | model disagrees: {(~agree).sum()} bets ROI {b.pl[~agree].mean()*100:+.1f}%")
