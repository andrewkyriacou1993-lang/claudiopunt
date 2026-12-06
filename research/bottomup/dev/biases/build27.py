import glob,os,re,unicodedata,numpy as np,pandas as pd,datetime as dt
AU={'sportsbet','pointsbetau','tab','ladbrokes_au','neds','betright','dabble_au','unibet','swiftbet'}
STAT={'Points':'pts','Rebounds':'reb','Assists':'ast','Threes':'tpm','PRA':'pra'}
def norm(s):
    s=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower().replace(".","").replace("'","")
    for suf in (" jr"," sr"," iii"," ii"," iv"):
        if s.endswith(suf): s=s[:-len(suf)]
    return " ".join(s.split())
def parse(p):
    sec=None;meta={};tips={};rows=[]
    for ln in open(p,encoding='utf-8',errors='replace'):
        ln=ln.rstrip('\n')
        if ln.startswith('###'): sec=ln[3:].strip();continue
        q=ln.split('|')
        if sec=='OAPI_META' and len(q)>=2: meta[q[0]]=q[1]
        elif sec=='OAPI_EVENTS' and len(q)>=2 and q[0]!='game': tips[q[0]]=q[1]
        elif sec=='OAPI_PROPS' and len(q)>=7 and q[0]!='book' and q[3] in STAT:
            try: rows.append((q[0],q[1],norm(q[2]),STAT[q[3]],float(q[4]),float(q[5]) if q[5] else np.nan,float(q[6]) if q[6] else np.nan))
            except ValueError: pass
    return meta,tips,rows
out=[]
for f in sorted(glob.glob('/home/claude/oh27/*/oapih_*.txt')):
    m=re.search(r'oapih_(\d{4}-\d{2}-\d{2})_(\w+)\.txt',f); slate,kind=m.groups()
    meta,tips,rows=parse(f); ts=meta.get('snapshot_ts','')
    D=pd.DataFrame(rows,columns=['book','game','pn','stat','line','over','under'])
    D['tip']=D.game.map(tips); D=D[D.tip>ts]  # pregame only
    D['slate']=slate; D['kind']=kind; out.append(D)
A=pd.concat(out); A=A.drop_duplicates(['slate','kind','book','game','pn','stat'])
# per game prefer close
has_close=A[A.kind=='close'][['slate','game']].drop_duplicates().assign(hc=1)
A=A.merge(has_close,on=['slate','game'],how='left'); A=A[(A.kind=='close')|(A.hc.isna())]
B=A.dropna(subset=['over','under']).copy()
B['pf']=(1/B.over)/((1/B.over)+(1/B.under))
G=B.groupby(['slate','kind','game','pn','stat','line'])
cons=G.pf.median().rename('p_cons'); nb=G.size().rename('n_books')
au=A[A.book.isin(AU)].groupby(['slate','kind','game','pn','stat','line']).agg(best_over=('over','max'),best_under=('under','min' if False else 'max'))
sb=A[A.book=='sportsbet'].groupby(['slate','kind','game','pn','stat','line']).agg(sb_over=('over','max'),sb_under=('under','max'))
X=pd.concat([cons,nb],axis=1).join(au).join(sb).reset_index()
# results: slate is AEDT date; US date = slate-1
pg=pd.read_csv('/home/claude/bdb/work/pg_2027.csv'); pg['pn']=pg.name.map(norm); pg['reb']=pg.oreb+pg.dreb; pg['tpm']=pg.fg3m; pg['pra']=pg.pts+pg.reb+pg.ast
pg['slate']=(pd.to_datetime(pg.date,format='mixed')+pd.Timedelta(days=1)).dt.strftime('%Y-%m-%d')
T=pg.melt(id_vars=['slate','pn','tm','opp','min'],value_vars=['pts','reb','ast','tpm','pra'],var_name='stat',value_name='actual')
X=X.merge(T,on=['slate','pn','stat'],how='left')
print(len(X),'lines;',X.actual.notna().mean().round(3),'graded;', X.kind.value_counts().to_dict())
X.to_csv('props27.csv',index=False)
