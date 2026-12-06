import pandas as pd,numpy as np
X=pd.read_pickle('X2.pkl'); B=pd.read_pickle('B.pkl')
# 6 award chasers: top-5 in category at the end of previous month (20+ games), Feb onward
B['ym']=B.d8//100
res=[]
for stat in ('reb','ast','tpm'):
    m=B[B.gp>=20].sort_values('d8').groupby(['season','ym','pid']).last().reset_index()
    for (s,ym),g in m.groupby(['season','ym']):
        top=g.nlargest(5,stat+'_avg')
        for pn in top.pn: res.append((s,ym,stat,pn))
R=pd.DataFrame(res,columns=['season','ym','stat','pn'])
R['ym_next']=np.where(R.ym%100==12,(R.ym//100+1)*100+1,R.ym+1)
X['ym']=X.d8//100
X=X.merge(R[['season','ym_next','stat','pn']].rename(columns={'ym_next':'ym'}).assign(leader=1),on=['season','ym','stat','pn'],how='left')
X['leader']=X.leader.fillna(0)==1
late=(X.d8%10000)<500
def seg(m,label):
    out=[]
    for s in ('2024-25','2025-26','2026-27','ALL'):
        S=X[m&((X.season==s) if s!='ALL' else True)]
        if len(S)<50: out.append(f"{s}: —"); continue
        u=S[S.best_under<=6]; o=S[S.best_over<=6]
        pu=np.where(u.y==0,u.best_under-1,-1).mean()*100; po=np.where(o.y==1,o.best_over-1,-1).mean()*100
        out.append(f"{s}: n={len(S)} bias {(S.y-S.p_cons).mean()*100:+.1f}pp O {po:+.1f}% U {pu:+.1f}% | miss-by-5+ rate {((S.actual-S.line).abs()>=5).mean():.2f}")
    print(f"\n# {label}\n   "+"\n   ".join(out))
seg(X.leader&late,'6. category leaders (top 5 in reb/ast/threes), Feb-Apr, their category')
seg(X.leader&~late,'6b. category leaders, Nov-Jan (control)')
seg(X.stat.isin(['reb','ast','tpm'])&~X.leader&late&(X.line>=6),'6c. non-leaders reb/ast/threes Feb-Apr, lines 6+ (control)')
# leaders consistency: std of actual-line
for nm,m in (('leaders Feb-Apr',X.leader&late),('others same stats line 6+',X.stat.isin(['reb','ast'])&~X.leader&(X.line>=6))):
    S=X[m]; print(f"   consistency {nm}: sd(actual/line) {((S.actual/S.line)).std():.3f}")
# ===== game level
L=pd.read_csv('/home/claude/bdb/work/lines.csv',dtype={'date':str}); L['d8']=L.date.astype(int)
T=B.drop_duplicates(['d8','team'])[['d8','team','wpct','tg']]
L=L.merge(T.rename(columns={'team':'home','wpct':'h_w','tg':'h_tg'}),on=['d8','home'],how='left').merge(T.rename(columns={'team':'away','wpct':'a_w','tg':'a_tg'}),on=['d8','away'],how='left')
L=L[L.tot_close.notna()&L.sp_close.notna()&(L.h_tg>=15)&(L.a_tg>=15)].copy()
L['tot']=L.hs+L.as_; L['mar']=L.hs-L.as_   # home margin
L['over']=np.where(L.tot>L.tot_close,1,np.where(L.tot<L.tot_close,0,np.nan))
L['home_cover']=np.where(L.mar+L.sp_close>0,1,np.where(L.mar+L.sp_close<0,0,np.nan))
L['close']=(L.mar.abs()<=10)
L['marquee']=(L.h_w>=0.6)&(L.a_w>=0.6)
L['arena']=L.home.isin(['LAL','NYK','BOS','CHI','GSW'])
L['absp']=L.sp_close.abs(); L['spb']=pd.cut(L.absp,[-.1,3,6,9,30])
print("\n# GAME LEVEL (games after both teams' 15th game; totals/spreads at the close, need 52.4% to beat -110)")
for nm,m in (('all games',L.d8>0),('8. marquee: both teams 60%+ wins',L.marquee),('8b. at LAL/NYK/BOS/CHI/GSW',L.arena),('8c. marquee AND marquee arena',L.marquee&L.arena)):
    S=L[m]; print(f"   {nm:40s} n={len(S):4d} over {S.over.mean():.3f}  avg total vs close {(S.tot-S.tot_close).mean():+.1f}  | margin<=10 {S.close.mean():.3f}  underdog cover {1-np.where(S.sp_close<0,S.home_cover,1-S.home_cover)[~np.isnan(S.home_cover.values)].mean():.3f}")
# margin <=10 expected given spread bucket
exp=L.groupby('spb',observed=True).close.mean()
S=L[L.marquee]; e=S.spb.map(exp).astype(float).mean()
print(f"   9. marquee games decided by 10 or less: {S.close.mean():.3f} vs {e:.3f} expected for their spreads (n={len(S)})")
for s,g in L.groupby('season'):
    m=g[g.marquee]; print(f"      {s}: marquee n={len(m)} over {m.over.mean():.3f} | margin<=10 {m.close.mean():.3f} vs exp {m.spb.map(exp).astype(float).mean():.3f}")
# refs: superstar FTA by home/away?  star FTA vs avg in marquee arenas / national games
st=B[(B.pts_avg>=24)&(B.gp>=10)].copy(); st['ftd']=st.fta-st.fta_avg
st['marq']=st.home.isin(['LAL','NYK','BOS','CHI','GSW'])
print(f"\n# 11b. stars' free-throw attempts vs their own average: home {st[st.is_home==1].ftd.mean():+.2f}, away {st[st.is_home==0].ftd.mean():+.2f}, at marquee arenas {st[st.marq].ftd.mean():+.2f} (n={len(st)})")
