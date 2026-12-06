import sys,unicodedata,pandas as pd,numpy as np
sys.path.insert(0,'/home/claude/bu/code'); import markets
X=pd.DataFrame(markets.props('/home/claude/h25/oapih','morning'))
def norm(s):
    s=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower().replace(".","").replace("'","")
    for suf in (" jr"," sr"," iii"," ii"," iv"):
        if s.endswith(suf): s=s[:-len(suf)]
    return " ".join(s.split())
X['pn']=X.player.map(norm); X['d8']=X.date_us.astype(int)
pg=pd.read_pickle('/home/claude/bu/code/cache/boxes.pkl'); pg=pg[(pg.date<'20250501')&(pg.dnp!=True)&(pg['min']>0)].copy(); pg['pn']=pg.name.map(norm)
pg['d8']=pg.date.astype(int); pg['tm']=pg.team; pg['pra']=pg.pts+pg.reb+pg.ast
T=pg.melt(id_vars=['d8','pn','tm'],value_vars=['pts','reb','ast','tpm','pra'],var_name='stat',value_name='actual').rename(columns={'tm':'team'})
X=X.merge(T,on=['d8','pn','stat'],how='left')
# main line per player-stat = most books
X=X.sort_values('n_books').drop_duplicates(['d8','pn','stat'],keep='last')
print(len(X),'main lines; graded',X.actual.notna().mean().round(3),'; with AU price',X.best_under.notna().mean().round(3),'; n_books median',X.n_books.median())
X.to_csv('props25.csv',index=False)
