import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/pat'); from nrm import norm
P=pd.read_csv('ddprices.psv',sep='|',names=['d8','game','book','player','mkt','yes','no']); P['pn']=P.player.map(norm)
AU={'sportsbet','pointsbetau','ladbrokes_au','neds','tab','tabtouch','betright','unibet','dabble_au','betr_au'}
US={'draftkings','fanduel','williamhill_us','betmgm','fanatics','betrivers'}
P=P[P.yes>1]
au=P[P.book.isin(AU)].groupby(['d8','pn','mkt']).agg(best=('yes','max'),au_med=('yes','median'),n_au=('yes','size')).reset_index()
bb=P[P.book.isin(AU)].sort_values('yes').groupby(['d8','pn','mkt']).book.last().rename('best_book').reset_index()
us=P[P.book.isin(US)].groupby(['d8','pn','mkt']).agg(us_best=('yes','max'),us_med=('yes','median'),n_us=('yes','size')).reset_index()
M=au.merge(bb,on=['d8','pn','mkt']).merge(us,on=['d8','pn','mkt'],how='left')
D=pd.concat([pd.read_csv(f).assign(season=s) for s,f in (('2024-25','/home/claude/bu/code/out/ddc25_dd.csv'),('2025-26','/home/claude/bu/code/out/v_imp2_dd.csv'),('2026-27','/home/claude/bu/code/out/ddc27_dd.csv'))],ignore_index=True)
D['pn']=D.player.map(norm); D['d8']=D.date.astype(int); D=D.drop_duplicates(['d8','pn'])
lg=lambda p:np.log(np.clip(p,1e-4,1-1e-4)/(1-np.clip(p,1e-4,1-1e-4))); sg=lambda x:1/(1+np.exp(-x))
D['pc_DD']=sg(1.161*lg(D.p_dd)-0.062); D['pc_TD']=sg(1.269*lg(D.p_td)+0.358)
R=[]
for mk,pc,y in (('DD','pc_DD','dd'),('TD','pc_TD','td')):
    X=M[M.mkt==mk].merge(D[['d8','pn','season',pc,y]].rename(columns={pc:'p',y:'y'}),on=['d8','pn'],how='inner'); X['mk']=mk; R.append(X)
X=pd.concat(R); X['pl']=np.where(X.y==1,X.best-1,-1.0); X['ev']=X.p*X.best-1
X['us_imp']=1/X.us_med
print('matched',len(X),X.groupby(['mk','season']).size().to_dict())
def r(m,l):
    S=X[m]; g=S.groupby('season').pl.agg(['size','mean'])
    print(f"  {l:55s} n={len(S):5d} ROI {S.pl.mean()*100:+6.1f}% ±{S.pl.std()/np.sqrt(max(len(S),1))*100:.1f} | "+" ".join(f"{s} {v['mean']*100:+.1f}% ({int(v['size'])})" for s,v in g.iterrows()))
for mk in ('DD','TD'):
    print(f"\n== {mk} (best AU 'Yes' price, closing snapshot)")
    B=X.mk==mk
    print(f"  calibration: model {X[B].p.mean():.3f} vs actual {X[B].y.mean():.3f}; AU best implies {(1/X[B].best).mean():.3f}; US median implies {X[B].us_imp.mean():.3f}")
    r(B,'blanket: every Yes at best AU price')
    for e in (0,0.05,0.10,0.20): r(B&(X.ev>=e),f'model edge {int(e*100)}%+')
    r(B&(X.ev>=0.05)&(X.best>X.us_med),'model 5%+ AND AU best beats US median price')
    r(B&(X.ev>=0.05)&(X.best>=X.us_best),'model 5%+ AND AU best >= best US price')
    r(B&(X.best>=X.us_best*1.1),'no model: AU best 10%+ above best US price')
    if mk=='DD':
        for lo,hi in ((1,1.5),(1.5,2.5),(2.5,4),(4,8),(8,100)): r(B&(X.ev>=0.05)&(X.best>=lo)&(X.best<hi),f'model 5%+, odds {lo}-{hi}')
    print('  by book (model 5%+):',X[B&(X.ev>=0.05)].groupby('best_book').pl.agg(['size','mean']).round(3).to_dict('index'))
X.to_pickle('ddX.pkl')
