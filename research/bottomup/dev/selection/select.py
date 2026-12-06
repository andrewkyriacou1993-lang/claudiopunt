import pandas as pd,numpy as np
exec(open('test_trk.py').read().split("X=pd.read_pickle")[0].replace("print(f'league","pass #"))
B=pd.read_pickle('/home/claude/pat/bets2.pkl'); Xm=pd.read_pickle('/home/claude/factors/Xm.pkl')
f=['d8','pn','game_pace_rel','dvp_ast','dvp_reb']
B=B.drop(columns=[c for c in f if c in B.columns and c not in ('d8','pn')]).merge(Xm[f].drop_duplicates(['d8','pn']),on=['d8','pn'],how='left')
B=B.merge(T[['d8','pn','ast_luck','reb_luck','p_Pas_MIN','gp']].rename(columns={'gp':'tgp'}),on=['d8','pn'],how='left')
B['al']=B.ast_luck*B.p_Pas_MIN; B['rl']=B.reb_luck*B.p_Pas_MIN
ov=B.side=='Over'
def vote(x,lo,hi): return np.where(x.isna(),0,np.where(x>=hi,np.where(ov,1,-1),np.where(x<=lo,np.where(ov,-1,1),0)))
B['trk']=np.select([B.stat=='ast',B.stat=='reb',B.stat=='pra'],[vote(B.al,-0.30,0.30),vote(B.rl,-0.46,0.57),vote(B.al,-0.28,0.30)],0)
B['trk']=np.where(B.tgp>=10,B.trk,0)
B['mu']=np.select([B.stat=='ast',B.stat.isin(['reb','pra'])],[vote(B.dvp_ast,0.933,1.057),vote(B.game_pace_rel,-0.97,0.9)],0)
# sharp reference (Pinnacle) where available
B['psharp']=np.where(ov,B.p_pin,1-B.p_pin); B['evs']=B.psharp*B.odds-1
B['sharp']=np.where(B.p_pin.isna(),0,np.where(B.evs>=0,1,-1))
B['core']=(B.odds<=2.5)&(B.n_books>=3)
B['late']=(B.d8%10000)<500
B['agree']=(B.trk==1).astype(int)+(B.mu==1).astype(int)+(B.sharp==1).astype(int)
B['against']=(B.trk==-1).astype(int)+(B.mu==-1).astype(int)+(B.sharp==-1).astype(int)
def r(m,l):
    S=B[m]; g=S.groupby('season').pl.agg(['size','mean'])
    days=B.d8.nunique()
    print(f"{l:62s} n={len(S):6d} ({len(S)/days:4.1f}/day) ROI {S.pl.mean()*100:+5.1f}% ±{S.pl.std()/np.sqrt(max(len(S),1))*100:.1f} | "+" ".join(f"{s} {v['mean']*100:+.1f}%" for s,v in g.iterrows()))
r(B.pl>-9,'all model picks EV 8%+')
r(B.against==0,'nothing against (no sharp/tracking/matchup disagreeing)')
r((B.against==0)&B.core,'+ core (odds<=2.50, 3+ books)')
r((B.against==0)&B.core&(B.agree>=1),'+ at least 1 signal agreeing')
r((B.against==0)&B.core&(B.agree>=2),'+ at least 2 signals agreeing')
r((B.against==0)&(B.agree>=1),'nothing against + 1 agreeing (any odds)')
r((B.against==0)&(B.agree>=2),'nothing against + 2 agreeing (any odds)')
late_ok=~(B.late&ov)
r((B.against==0)&B.core&(B.agree>=1)&late_ok,'core + 1 agreeing + nothing against + no late-season overs')
r((B.against==0)&B.core&(B.agree>=1)&late_ok&(B.ev>=0.12),'... + model edge 12%+')
r((B.against==0)&B.core&(B.agree>=1)&late_ok&(B.role!='rotation 18-28'),'... + not 18-28 min player')
print('\nby stat for core + 1 agreeing + nothing against + no late overs:')
M=(B.against==0)&B.core&(B.agree>=1)&late_ok
for st in ('pts','reb','ast','pra','tpm'): r(M&(B.stat==st),'   '+st)
for sd in ('Over','Under'): r(M&(B.side==sd),'   '+sd)
B.to_pickle('/home/claude/pat/bets3.pkl')
