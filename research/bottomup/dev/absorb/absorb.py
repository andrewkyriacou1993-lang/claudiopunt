"""Who absorbs minutes when a rotation player is out: teammate's on-court share in past stints with the out players OFF court."""
import pandas as pd, numpy as np, unicodedata, re, sys, pickle
def norm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s)
    s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return ' '.join(s.split())
ST=pd.concat([pd.read_csv(f'stints_{t}.csv.gz',usecols=['game_id','date','team','five','dt']) for t in (2025,2026,2027)])
ST['d8']=pd.to_datetime(ST.date,format='mixed').dt.strftime('%Y%m%d').astype(int)
ST['P']=ST.five.fillna('').map(lambda f: frozenset(norm(x) for x in f.split('|') if x))
ST=ST[ST.dt>0]
# team-game list and per-game minutes from stints (for "who was out": rotation players by recent minutes)
TG={}
for (tm,gid,d8),g in ST.groupby(['team','game_id','d8']):
    secs={}
    for P,dt in zip(g.P,g.dt):
        for p in P: secs[p]=secs.get(p,0)+dt
    TG.setdefault(tm,[]).append((d8,gid,g[['P','dt']].values,secs))
for tm in TG: TG[tm].sort(key=lambda x:(x[0],x[1]))
HALF=20; K=2880.0   # game-decay half-life (games) and prior weight in team-seconds (48 min)
def feats(tm, d8, outs, players):
    """outs/players: normalized names. Uses only team games before d8."""
    hist=[x for x in TG.get(tm,[]) if x[0]<d8][-60:]
    if not hist: return {}
    n=len(hist); w=np.array([0.5**((n-1-i)/HALF) for i in range(n)])
    # per player: only games he appeared in (the eval is conditional on playing)
    tot_all={}; on_all={}; tot_wo={}; on_wo={}
    for wi,(d,gid,arr,secs) in zip(w,hist):
        here=[p for p in players if p in secs]
        if not here: continue
        for P,dt in arr:
            wo = not (P & outs)
            for p in here:
                tot_all[p]=tot_all.get(p,0)+wi*dt
                if p in P: on_all[p]=on_all.get(p,0)+wi*dt
                if wo:
                    tot_wo[p]=tot_wo.get(p,0)+wi*dt
                    if p in P: on_wo[p]=on_wo.get(p,0)+wi*dt
    out={}
    for p in players:
        if not tot_all.get(p): continue
        base=on_all.get(p,0)/tot_all[p]
        sh=(on_wo.get(p,0)+K*base)/(tot_wo.get(p,0)+K)
        out[p]=(48*sh, 48*base, tot_wo.get(p,0)/60)
    return out
def recent_rotation(tm, d8, n=10, mins=20):
    hist=[x for x in TG.get(tm,[]) if x[0]<d8][-n:]
    if len(hist)<3: return set()
    tot={}
    for d,gid,arr,secs in hist:
        for p,s in secs.items(): tot[p]=tot.get(p,0)+s/60
    return {p for p,m in tot.items() if m/len(hist)>=mins}
if __name__=='__main__':
    tag=sys.argv[1]
    PL=pd.read_csv(f'/home/claude/bu/code/out/{tag}_players.csv'); PL=PL[PL.act_min.notna()]
    PL['p']=PL.player.map(norm)
    rows=[]
    for (d8,tm),g in PL.groupby(['date','team']):
        today=[x for x in TG.get(tm,[]) if x[0]==d8]
        if not today: continue
        played=set(today[0][3])   # who actually got on court today (stints) = perfect availability, same as the model run
        rot=recent_rotation(tm,d8)
        outs=frozenset(rot-played)
        F=feats(tm,d8,outs,set(g.p))
        for r in g.itertuples():
            if r.p not in F: continue
            m_wo,m_base,sec_wo=F[r.p]
            rows.append(dict(date=d8,team=tm,player=r.player,p=r.p,n_out=len(outs),exp_min=r.exp_min,act_min=r.act_min,stint_min=m_wo,base_min=m_base,team_min_wo=sec_wo))
    R=pd.DataFrame(rows); R.to_csv(f'absorb_{tag}.csv',index=False); print(len(R), (R.n_out>0).mean().round(3))
