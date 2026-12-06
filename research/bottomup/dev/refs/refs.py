import pandas as pd, numpy as np, re
from scipy import stats
F = {2025:'Past Seasons/2024-2025_NBA_Box_Score_Team-Stats.xlsx', 2026:'Past Seasons/2025-2026_NBA_Box_Score_Team-Stats.xlsx',
     2027:'Current Season/12-04-2026-nba-season-team-feed (1).xlsx'}
R=[]
for s,f in F.items():
    X=pd.read_excel('/home/claude/bdb/'+f); X.columns=[re.sub(r'\s+',' ',str(c)).strip() for c in X.columns]
    X=X[~X['BIGDATABALL DATASET'].str.contains('Playoff|Play-In',na=False)]
    for gid,G in X.groupby('GAME-ID'):
        if len(G)!=2: continue
        a=G[G['VENUE (R/H/N)']!='H'].iloc[0] if (G['VENUE (R/H/N)']=='H').sum()==1 else G.iloc[0]
        h=G[G['VENUE (R/H/N)']=='H'].iloc[0] if (G['VENUE (R/H/N)']=='H').sum()==1 else G.iloc[1]
        refs=[str(x).strip() for x in (a['CREW CHIEF'],a['REFEREE & UMPIRE'],h['REFEREE & UMPIRE'],h['CREW CHIEF']) if isinstance(x,str) and x.strip()]
        R.append(dict(season=s,gid=gid,refs='|'.join(sorted(set(refs))),fta=a['FTA']+h['FTA'],pf=a['PF']+h['PF'],poss=(a['POSS']+h['POSS'])/2))
R=pd.DataFrame(R)
L=pd.read_csv('/home/claude/bdb/work/lines.csv').merge(R,on=['season','gid'])
L=L.sort_values(['date','gid']).reset_index(drop=True)
L['res']=L.total-L.tot_close; L['res_open']=L.total-L.tot_open; L['move']=L.tot_close-L.tot_open
lg_fta=L.fta.mean()
print(len(L),'games; crews with 3 refs:',(L.refs.str.count(r'\|')==2).mean().round(3))
for K in (10,30,60):
    hist={}; sc=[]; sf=[]
    for r in L.itertuples():
        rs=[x for x in r.refs.split('|') if x]
        vals=[]; fv=[]
        for x in rs:
            n,sres,sfta=hist.get(x,(0,0.0,0.0))
            vals.append(sres/(n+K)); fv.append(sfta/(n+K))
        sc.append(np.mean(vals) if vals else 0.0); sf.append(np.mean(fv) if fv else 0.0)
        for x in rs:
            n,sres,sfta=hist.get(x,(0,0.0,0.0)); hist[x]=(n+1,sres+r.res,sfta+(r.fta-lg_fta))
    L[f'crew{K}']=sc; L[f'crewfta{K}']=sf
    test=L[L.season>=2026]
    for col in (f'crew{K}',f'crewfta{K}'):
        c1=stats.pearsonr(test[col],test.res); c2=stats.pearsonr(test[col],test.move); c3=stats.pearsonr(test[col],test.res_open)
        print(f"K={K} {col:10s}: vs result-close r={c1[0]:+.3f} (p {c1[1]:.2f}) | vs close-open r={c2[0]:+.3f} (p {c2[1]:.2f}) | vs result-open r={c3[0]:+.3f} (p {c3[1]:.2f})")
L.to_csv('/home/claude/bdb/work/refs_games.csv',index=False)
