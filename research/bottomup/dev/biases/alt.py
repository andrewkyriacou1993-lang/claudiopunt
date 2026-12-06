import pandas as pd,numpy as np,unicodedata
def norm(s):
    s=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower().replace(".","").replace("'","")
    for suf in (" jr"," sr"," iii"," ii"," iv"):
        if s.endswith(suf): s=s[:-len(suf)]
    return " ".join(s.split())
rows=[]
for ln in open('alt3.psv'):
    d,g,b,p,lad=ln.rstrip('\n').split('|',4)
    for kv in lad.split():
        k,v=kv.split('='); rows.append((int(d),g,b,norm(p),float(k),float(v)))
A=pd.DataFrame(rows,columns=['d8','game','book','pn','k','odds'])
pg=pd.read_csv('/home/claude/bdb/work/pg_2026.csv'); pg['pn']=pg.name.map(norm)
pg['d8']=pd.to_datetime(pg.date,format='mixed').dt.strftime('%Y%m%d').astype(int)
A=A.merge(pg[['d8','pn','fg3m','min']],on=['d8','pn'],how='left')
print('graded',A.fg3m.notna().mean().round(3), len(A)); A=A[A.fg3m.notna()]
A['win']=A.fg3m>A.k; A['pl']=np.where(A.win,A.odds-1,-1); A['m']=A.d8//100
A['bucket']=pd.cut(A.odds,[1,1.5,2,3,5,8,15,30,1000])
print(A.groupby('book').size().to_dict())
t=A.groupby('bucket',observed=True).agg(n=('pl','size'),implied=('odds',lambda o:(1/o).mean()),hit=('win','mean'),roi=('pl','mean'))
print(t.round(3))
print("\nROI by book x bucket (%)"); print((A.pivot_table(index='book',columns='bucket',values='pl',aggfunc='mean',observed=True)*100).round(1))
print("\nn by book x bucket"); print(A.pivot_table(index='book',columns='bucket',values='pl',aggfunc='size',observed=True))
A['half']=np.where(A.d8<20260115,'H1','H2')
print("\nROI by half x bucket"); print((A.pivot_table(index='half',columns='bucket',values='pl',aggfunc='mean',observed=True)*100).round(1))
A.to_pickle('alt3.pkl')
