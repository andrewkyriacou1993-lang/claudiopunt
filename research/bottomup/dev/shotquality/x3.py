import pandas as pd, numpy as np, unicodedata, re
from sklearn.linear_model import LogisticRegression
P='/home/claude/bdb/pbp/'
F={2025:'[10-22-2024]-[06-22-2025]-combined-stats.csv',2026:'[10-21-2025]-[06-13-2026]-combined-stats.csv'}
def norm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s)
    s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return ' '.join(s.split())
S=[]
for t,f in F.items():
    want=['game_id','data_set','date','period','event_type','result','description','shot_distance','player','qualifiers1','qualifiers2','qualifiers3']
    hdr=pd.read_csv(P+f,nrows=0).columns
    d=pd.read_csv(P+f,usecols=[c for c in want if c in hdr],low_memory=False)
    for c in want:
        if c not in d: d[c]=''
    d=d[(d.event_type=='shot')&d.description.str.contains('3PT',na=False)&~d.data_set.str.contains('Playoff|Play-In',na=False)].copy()
    d['season']=t; S.append(d)
s=pd.concat(S)
de=s.description.str.lower()
s['shot_distance']=pd.to_numeric(s.shot_distance,errors='coerce').fillna(pd.to_numeric(s.description.str.extract(r"(\d+)'")[0],errors='coerce')).fillna(25)
print(s.groupby('season').shot_distance.describe())
X=pd.DataFrame({'corner':(s.shot_distance<23.6).astype(int),'deep':(s.shot_distance-25).clip(0,10),'heave':(s.shot_distance>35).astype(int),
 'pull':de.str.contains('pullup').astype(int),'step':de.str.contains('step back').astype(int),'run':de.str.contains('running').astype(int)})
y=(s.result=='made').astype(int)
tr=s.season==2025
m=LogisticRegression(C=10,max_iter=500).fit(X[tr],y[tr]); print(dict(zip(X.columns,m.coef_[0].round(3))))
s['x']=m.predict_proba(X)[:,1]; s['y']=y
from sklearn.metrics import log_loss
print('2025-26 log-loss xFG',round(log_loss(y[~tr],s.x[~tr]),4),'flat',round(log_loss(y[~tr],np.full((~tr).sum(),y[tr].mean())),4), 'xFG sd',s.x.std().round(4))
s['name']=s.player.astype(str).str.split('/',n=1).str[-1].map(norm)
s['d8']=pd.to_datetime(s.date,format='mixed').dt.strftime('%Y%m%d').astype(int)
G=s.groupby(['season','d8','game_id','name']).agg(tpa=('y','size'),tpm=('y','sum'),xtpm=('x','sum')).reset_index()
G.to_csv('/home/claude/val/work/x3_games.csv',index=False); print(len(G))
