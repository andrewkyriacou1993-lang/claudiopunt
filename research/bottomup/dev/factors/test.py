import pandas as pd,numpy as np
X=pd.read_pickle('X.pkl'); B=pd.read_pickle('B.pkl')
X=X.sort_values('d8')
# hot streak: last 3 props on same stat all overs
X['prev3']=X.groupby(['season','pn','stat']).y.transform(lambda s:s.shift().rolling(3).sum())
X['prev5']=X.groupby(['season','pn','stat']).y.transform(lambda s:s.shift().rolling(5).sum())
X['star']=(X.pts_avg>=24)&(X.gp>=10)
X['mon']=X.d8%10000
def seg(m,label,side=None):
    out=[]
    for s in ('2024-25','2025-26','2026-27','ALL'):
        S=X[m&((X.season==s) if s!='ALL' else True)]
        if len(S)<60: out.append(f"{s}: —"); continue
        bias=(S.y-S.p_cons).mean()*100
        u=S[S.best_under<=6]; o=S[S.best_over<=6]
        pu=np.where(u.y==0,u.best_under-1,-1).mean()*100; po=np.where(o.y==1,o.best_over-1,-1).mean()*100
        out.append(f"{s}: n={len(S)} bias {bias:+.1f}pp O {po:+.1f}% U {pu:+.1f}%")
    print(f"\n# {label}\n   "+"\n   ".join(out))
seg(X.y>=0,'baseline: all main props')
# 1 old team
X['vs_old']=[ (isinstance(t,set) and o in t) for t,o in zip(X.old_teams,X.opp)]
seg(X.vs_old,'1. player vs a former team (all stats)')
seg(X.vs_old&X.stat.isin(['pts','pra']),'1b. vs former team, points/PRA')
# 2 superstar matchup: star vs opponent star
seg(X.star&(X.opp_star>=1)&X.stat.isin(['pts','pra']),'2. star (24+ ppg) facing another 25+ ppg star: points/PRA')
seg(X.star&(X.opp_star==0)&X.stat.isin(['pts','pra']),'2c. star with no opposing star: points/PRA (control)')
# 3 streaks
seg((X.prev3==3),'3. after 3 straight overs (same stat)')
seg((X.prev5==5),'3b. after 5 straight overs')
seg((X.prev3==0),'3c. after 3 straight unders')
# 5 superstar vs weak team: facilitate
weak=(X.opp_wpct<0.4)
seg(X.star&weak&(X.stat=='pts'),'5. star vs weak team (<40% wins): points')
seg(X.star&weak&(X.stat=='ast'),'5b. star vs weak team: assists')
seg(X.star&weak&(X.prev3==3)&(X.stat=='pts'),'5c. star vs weak team after 3 straight points overs: points')
seg(X.star&weak&(X.prev3>=2)&(X.stat=='ast'),'5d. star vs weak team after good run: assists')
# 7 marquee arenas
marq=X.home.isin(['LAL','NYK','BOS','CHI'])
seg(marq&(X.is_home==0),'7. away players at LAL/NYK/BOS/CHI')
seg(marq&(X.is_home==0)&X.star,'7b. away STARS at LAL/NYK/BOS/CHI')
seg(marq&(X.is_home==1),'7c. home players at LAL/NYK/BOS/CHI')
# 10 teammate out
seg((X.mates_out>=1)&X.stat.isin(['pts','pra']),'10. an 18+ ppg teammate out: points/PRA')
seg((X.mates_out>=1)&(X.stat=='ast'),'10b. 18+ ppg teammate out: assists')
seg((X.mates_out>=2)&X.stat.isin(['pts','pra']),'10c. two 18+ ppg teammates out: points/PRA')
# 11 star foul favour: high-FTA stars
seg(X.star&(X.fta_avg>=7)&(X.stat=='pts'),'11. stars who draw 7+ FTA/game: points')
X.to_pickle('X2.pkl')
