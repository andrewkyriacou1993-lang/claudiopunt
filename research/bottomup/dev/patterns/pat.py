import pandas as pd,numpy as np
X=pd.read_pickle('bets.pkl')
X['spb']=pd.cut(X.tm_spread,[-40,-9.5,-4.5,-0.5,4.5,9.5,40],labels=['fav 10+','fav 5-9','fav 1-4','dog 1-4','dog 5-9','dog 10+'])
X['totb']=pd.cut(X.tot_close,[0,220,228,236,999],labels=['<220','220-228','228-236','236+'])
X['b2b']=np.where(X.rest.astype(str).str.contains('B2B'),'B2B','rested')
X['role']=pd.cut(X.min_avg,[0,18,28,34,60],labels=['bench <18m','rotation 18-28','starter 28-34','heavy 34+'])
X['oddsb']=pd.cut(X.odds,[1,1.7,2.0,2.5,3.5,6],labels=['<1.70','1.70-2.00','2.00-2.50','2.50-3.50','3.50-6'])
X['evb']=pd.cut(X.ev,[0.08,0.12,0.2,0.35,9],labels=['8-12%','12-20%','20-35%','35%+'])
X['opp_q']=pd.cut(X.opp_wpct,[-.1,.4,.6,1.1],labels=['opp weak <40%','opp mid','opp strong 60%+'])
X['mon']=pd.to_datetime(X.d8.astype(str)).dt.strftime('%m-%b')
X['home_s']=np.where(X.is_home==1,'home','away')
X['mates']=np.where(X.mates_out>=1,'teammate out','full team')
X['books']=pd.cut(X.n_books,[0,2,4,99],labels=['1-2 books','3-4','5+'])
def tab(col,minn=150):
    g=X.groupby([col,'season'],observed=True).pl.agg(['size','mean']).unstack('season')
    a=X.groupby(col,observed=True).pl.agg(['size','mean','std'])
    out=pd.DataFrame({'n':a['size'],'ROI%':(a['mean']*100).round(1),'±':(a['std']/np.sqrt(a['size'])*100).round(1),
        '24-25':(g['mean']['2024-25']*100).round(1),'25-26':(g['mean']['2025-26']*100).round(1)})
    print(f"\n== {col}"); print(out[out.n>=minn].to_string())
print("ALL:", len(X), f"ROI {X.pl.mean()*100:+.1f}%", X.groupby('season').pl.mean().mul(100).round(1).to_dict())
for c in ['side','stat','spb','totb','b2b','role','oddsb','evb','opp_q','home_s','mates','books','mon']: tab(c)
# team-level: is it stable season to season?
for col in ('opp','team'):
    g=X.groupby([col,'season']).pl.mean().unstack()
    n=X.groupby([col,'season']).size().unstack()
    print(f"\n== by {col}: season-to-season correlation of ROI = {g['2024-25'].corr(g['2025-26']):+.2f} (30 teams)")
    print('   best 5 pooled:', (X.groupby(col).pl.mean()*100).round(1).nlargest(5).to_dict())
    print('   worst 5 pooled:', (X.groupby(col).pl.mean()*100).round(1).nsmallest(5).to_dict())
    both=g[(g['2024-25']>0.05)&(g['2025-26']>0.05)]; bad=g[(g['2024-25']<-0.05)&(g['2025-26']<-0.05)]
    print('   +5% in BOTH seasons:', (both*100).round(1).to_dict('index')); print('   -5% in BOTH seasons:', (bad*100).round(1).to_dict('index'))
# null: how many teams would be +5% in both by chance? shuffle
rng=np.random.default_rng(1); cnt=[]
for i in range(200):
    Y=X[['season','pl']].copy(); Y['opp']=rng.permutation(X.opp.values)
    g=Y.groupby(['opp','season']).pl.mean().unstack(); cnt.append(((g['2024-25']>0.05)&(g['2025-26']>0.05)).sum())
print('   chance level for "+5% in both" (shuffled teams): mean', np.mean(cnt).round(1),'teams')
X.to_pickle('bets2.pkl')
