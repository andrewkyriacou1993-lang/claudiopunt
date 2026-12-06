import pandas as pd,numpy as np,unicodedata
def norm(s):
    s=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower().replace(".","").replace("'","")
    for suf in (" jr"," sr"," iii"," ii"," iv"):
        if s.endswith(suf): s=s[:-len(suf)]
    return " ".join(s.split())
C=['d8','pn','stat','line','p_cons','best_over','best_under','actual','season']
a=pd.read_csv('/home/claude/h25/props25.csv'); a['season']='2024-25'
b=pd.read_csv('/home/claude/bu/code/out/v_imp_props.csv'); b['pn']=b.player.map(norm); b['d8']=b.date_us; b['season']='2025-26'
b=b.sort_values('n_books').drop_duplicates(['d8','pn','stat'],keep='last')
c=pd.read_csv('/home/claude/bias/props27.csv'); c['d8']=(pd.to_datetime(c.slate)-pd.Timedelta(days=1)).dt.strftime('%Y%m%d').astype(int); c['season']='2026-27'
c=c.sort_values('n_books').drop_duplicates(['d8','pn','stat'],keep='last')
P=pd.concat([a[C],b[C],c[C]]); P=P[P.actual.notna()&(P.actual!=P.line)&P.p_cons.notna()].copy(); P['y']=(P.actual>P.line).astype(int)
# box context
B=pd.read_pickle('/home/claude/bu/code/cache/boxes.pkl'); B=B[(B['min']>0)].copy(); B['pn']=B.name.map(norm); B['d8']=B.date.astype(int)
B=B.sort_values(['d8','gid'])
B['season']=np.where(B.d8<20250701,'2024-25',np.where(B.d8<20260701,'2025-26','2026-27'))
# season-to-date player averages (before this game)
g=B.groupby(['season','pid'])
for s in ('pts','reb','ast','tpm','fta','min'):
    B[s+'_avg']=g[s].transform(lambda x:x.shift().expanding().mean())
B['gp']=g.cumcount()
# old team: any earlier team (any season) different from current
B['teams_before']=None
seen={}; tb=[]
for pid,tm in zip(B.pid,B.team):
    s=seen.setdefault(pid,set()); tb.append(set(s)-{tm}); s.add(tm)
B['old_teams']=tb
# team records to date
G=B.drop_duplicates('gid')[['gid','d8','season','home','away','home_score','away_score']]
T=pd.concat([G.assign(team=G.home,win=G.home_score>G.away_score),G.assign(team=G.away,win=G.away_score>G.home_score)])[['gid','d8','season','team','win']].sort_values('d8')
gt=T.groupby(['season','team'])
T['wpct']=gt.win.transform(lambda x:x.shift().expanding().mean()); T['tg']=gt.cumcount()
B=B.merge(T[['gid','team','wpct','tg']],on=['gid','team'],how='left')
B=B.merge(T[['gid','team','wpct']].rename(columns={'team':'opp','wpct':'opp_wpct'}),on=['gid','opp'],how='left')
# opponent has a star (25+ ppg to date, 10+ games) playing
st=B[(B.pts_avg>=25)&(B.gp>=10)].groupby(['gid','team']).size().rename('nstar').reset_index()
B=B.merge(st.rename(columns={'team':'opp','nstar':'opp_star'}),on=['gid','opp'],how='left'); B['opp_star']=B.opp_star.fillna(0)
# key teammate out: a teammate averaging 18+ ppg (10+ games) who played the team's previous game... simpler: team's 18+ ppg players this season not in this box
stars=B[(B.pts_avg>=18)&(B.gp>=10)][['season','team','pid','d8']]
last=stars.groupby(['season','team','pid']).d8.agg(['min','max']).reset_index()
box_p=set(zip(B.gid,B.pid))
out_cnt=[]
gm=B.drop_duplicates(['gid','team'])[['gid','d8','season','team']]
L=last.merge(gm,on=['season','team']); L=L[(L.d8>L['min'])&(L.d8<=L['max']+30)]   # was a regular, game after his first 18+ status
L['missing']=[(g_,p_) not in box_p for g_,p_ in zip(L.gid,L.pid)]
oc=L[L.missing].groupby(['gid','team']).size().rename('mates_out').reset_index()
B=B.merge(oc,on=['gid','team'],how='left'); B['mates_out']=B.mates_out.fillna(0)
keep=['d8','pn','team','opp','is_home','home','away','wpct','opp_wpct','opp_star','old_teams','gp','pts_avg','reb_avg','ast_avg','tpm_avg','fta_avg','min_avg','mates_out','gid','fta','pts','season']
X=P.merge(B[keep].drop(columns='season'),on=['d8','pn'],how='left')
print('merge rate',X.team.notna().mean().round(3),len(X),X.groupby('season').size().to_dict())
X.to_pickle('X.pkl'); B.to_pickle('B.pkl')
