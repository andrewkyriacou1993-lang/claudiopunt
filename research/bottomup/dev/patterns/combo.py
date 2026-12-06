import pandas as pd,numpy as np
X=pd.read_pickle('bets2.pkl')
def r(m,label):
    S=X[m]; g=S.groupby('season').pl.agg(['size','mean'])
    print(f"{label:58s} n={len(S):6d} ROI {S.pl.mean()*100:+5.1f}% | 24-25 {g.loc['2024-25','mean']*100:+5.1f}% ({g.loc['2024-25','size']}) 25-26 {g.loc['2025-26','mean']*100:+5.1f}% ({g.loc['2025-26','size']})")
base=X.pl>-9
r(base,'all model bets EV8%+')
close=X.tm_spread.abs()<4.5
r(close,'close games (spread under 4.5)'); r(~close,'not close')
r(X.role=='rotation 18-28','18-28 min players'); r(X.role!='rotation 18-28','everyone else')
for side in ('Over','Under'):
    for ro in ['bench <18m','rotation 18-28','starter 28-34','heavy 34+']:
        r((X.side==side)&(X.role==ro),f'  {side} {ro}')
r(X.mates=='teammate out','teammate out (18+ ppg)'); 
r((X.mates=='teammate out')&(X.side=='Over'),'  teammate out, overs'); r((X.mates=='teammate out')&(X.side=='Under'),'  teammate out, unders')
F=(X.odds<=2.5)&(X.n_books>=3)
r(F,'FILTER A: odds<=2.50 and 3+ books on the line')
F2=F&(X.role!='rotation 18-28')&X.tot_close.between(220,236)
r(F2,'FILTER B: A + not 18-28 min + total 220-236')
F3=F&(X.side=='Under')
r(F3,'FILTER C: A + unders only')
r(F&(X.ev>=0.2),'FILTER D: A + edge 20%+')
r(F&(X.ev>=0.2)&(X.side=='Under'),'FILTER E: A + edge 20%+ + unders')
# chaos teams
for t in ['POR','UTA','NOP','CHO','MEM','WAS','SAS','BRK','DET','TOR']:
    r(X.team==t,f'  player on {t}')
r(X.opp.isin(['HOU','LAL']),'  vs HOU or LAL')
