import pandas as pd, numpy as np
AU={"sportsbet","pointsbetau","ladbrokes_au","neds","tab","betr_au","dabble_au","betright","unibet","playup"}
G=pd.read_pickle('games.pkl'); G=G[G.p.notna()]
bx=pd.read_pickle('/home/claude/bu/code/cache/boxes.pkl'); r=bx.drop_duplicates('gid'); r['game']=r.away+'@'+r.home
res=r.set_index(['date','game'])[['home_score','away_score']]
K=['us','game','mkt','line']
out=[]
for kind in ('morning','close'):
    S=G[G.kind==kind]
    pin=S[S.book=='pinnacle'].groupby(K).p.first().rename('pin')
    X=S[S.book.isin(AU)].join(pin,on=K).dropna(subset=['pin'])
    # p = no-vig prob of side a (sp: away covers; tot: over)
    X['ev_a']=X.pin*X.a-1; X['ev_b']=(1-X.pin)*X.b-1
    X=X.join(res,on=['us','game']).dropna(subset=['home_score'])
    mg=X.home_score-X.away_score; tt=X.home_score+X.away_score
    # sp line = home spread; away covers if  -mg > ... away covers when margin_home + line < 0 ; home covers when margin_home + line > 0
    X['a_win']=np.where(X.mkt=='sp', np.sign(-(mg+X.line)), np.sign(tt-X.line))
    for side,ev,pr,w in (('a','ev_a','a',1),('b','ev_b','b',-1)):
        Y=X[X[ev]>0].copy(); Y['ev']=Y[ev]; Y['pr']=Y[pr]; Y['w']=Y.a_win*w; Y['side']=side; Y['kind']=kind; out.append(Y)
B=pd.concat(out); B=B[B.w!=0]; B=B.sort_values('ev',ascending=False).drop_duplicates(['kind','us','game','mkt','side'])
B['pl']=np.where(B.w>0,B.pr-1,-1.)
for kind,g in B.groupby('kind'):
    print(kind, ' | '.join(f"EV>={t:.0%}: {len(s)} bets ROI {s.pl.mean()*100:+.1f}%" for t in (0,.02,.04) for s in [g[g.ev>=t]]))
# lag on game lines: same line both snapshots
S=G.set_index(['kind']+K+['book']).p
m=G[G.kind=='morning'].set_index(K+['book']).p; c=G[G.kind=='close'].set_index(K+['book']).p
J=pd.concat([m.rename('m'),c.rename('c')],axis=1).dropna().reset_index()
pm=J[J.book=='pinnacle'].set_index(K)[['m','c']].rename(columns={'m':'pm','c':'pc'})
J=J[J.book.isin(AU)].join(pm,on=K).dropna(); J['dP']=J.pc-J.pm; J['dA']=J.c-J.m
print(f"game lines: {len(J)} AU book-lines at both snapshots; Pinnacle moved >=3pp on {np.mean(J.dP.abs()>=.03):.0%}; AU slope on Pinnacle move {np.polyfit(J.dP,J.dA,1)[0]:.2f}")
