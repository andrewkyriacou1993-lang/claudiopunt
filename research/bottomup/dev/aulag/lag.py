import glob, re, os, numpy as np, pandas as pd, unicodedata
from datetime import date, timedelta
RAW='/home/claude/bu/oapih/raw'
AU={"sportsbet","pointsbetau","ladbrokes_au","neds","tab","betr_au","dabble_au","betright","unibet","playup"}
STAT={"Points":"pts","Rebounds":"reb","Assists":"ast","Threes":"tpm","PRA":"pra","Steals":"stl","Blocks":"blk"}
def norm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s)
    s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return ' '.join(s.split())
def parse(f):
    B,cur={},None
    for ln in open(f,encoding='utf-8'):
        ln=ln.rstrip('\n')
        if ln.startswith('###'): cur=ln[3:]; B[cur]=[]; continue
        if cur and ln: B[cur].append(ln.split('|'))
    meta=dict(r[:2] for r in B.get('OAPI_META',[]) if len(r)>=2)
    tips={r[0]:r[1] for r in B.get('OAPI_EVENTS',[])[1:] if len(r)>=2}
    return meta,tips,B
def nv(o,u):
    try:
        o,u=float(o),float(u); 
        if o<=1 or u<=1: return None
        return (1/o)/((1/o)+(1/u))
    except: return None
P=[]; G=[]
for f in sorted(glob.glob(f'{RAW}/oapih_*_*.txt')):
    m=re.search(r'oapih_(\d{4}-\d{2}-\d{2})_(morning|close)',f); d_aedt,kind=m.groups()
    y,mo,dd=map(int,d_aedt.split('-')); us=(date(y,mo,dd)-timedelta(days=1)).strftime('%Y%m%d')
    meta,tips,B=parse(f); ts=pd.Timestamp(meta.get('snapshot_ts'))
    for r in B.get('OAPI_PROPS',[])[1:]:
        if len(r)<7 or r[3] not in STAT: continue
        bk,g,pl,st,line,o,u=r[:7]; tip=tips.get(g)
        if tip is None or pd.Timestamp(tip)<=ts: continue      # drop games already started
        try: line=float(line)
        except: continue
        P.append((us,kind,g,norm(pl),STAT[st],line,bk,float(o) if o else np.nan,float(u) if u else np.nan,nv(o,u),(pd.Timestamp(tip)-ts).total_seconds()/3600))
    for r in B.get('OAPI_GAMES',[])[1:]:
        if len(r)<6 or r[2] not in ('sp','tot'): continue
        bk,g,mk,line,a,b=r[:6]; tip=tips.get(g)
        if tip is None or pd.Timestamp(tip)<=ts or line=='': continue
        G.append((us,kind,g,mk,float(line),bk,float(a),float(b),nv(a,b)))
P=pd.DataFrame(P,columns=['us','kind','game','player','stat','line','book','o','u','p','hrs_to_tip'])
G=pd.DataFrame(G,columns=['us','kind','game','mkt','line','book','a','b','p'])
P.to_pickle('/home/claude/val/lag/props.pkl'); G.to_pickle('/home/claude/val/lag/games.pkl')
print(len(P),len(G)); print(P.groupby('kind').hrs_to_tip.describe())
print(P[P.book=='pinnacle'].groupby('kind').size())
