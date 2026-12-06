import pandas as pd,numpy as np,itertools
B=pd.read_pickle('bets3.pkl')
# one pick per player / stat / side / day (best edge) so lines of the same bet don't count many times
B=B.sort_values('ev',ascending=False).drop_duplicates(['d8','pn','stat','side']).copy()
B['line_size']=pd.cut(B.line,[-1,3,8,15,25,99],labels=['line<=3','3-8','8-15','15-25','25+']).astype(str)
B['star']=np.where(B.pts_avg>=22,'star 22+ppg',np.where(B.pts_avg>=14,'14-22ppg','<14ppg'))
B['sharp_s']=B.sharp.map({1:'beats Pinnacle',-1:'under Pinnacle',0:'no Pinnacle'})
B['trk_s']=B.trk.map({1:'tracking agrees',-1:'tracking against',0:'tracking neutral'})
B['mu_s']=B.mu.map({1:'matchup agrees',-1:'matchup against',0:'matchup neutral'})
B['core_s']=np.where(B.core,'core','not core')
B['phase']=np.where(B.late,'Jan-Apr','Nov-Dec')
B['ha']=np.where(B.is_home==1,'home','away')
B['oppq']=B.opp_q.astype(str); B['teamq']=pd.cut(B.wpct,[-.1,.4,.6,1.1],labels=['team weak','team mid','team strong']).astype(str)
F={'stat':'stat','side':'side','odds':'oddsb','edge':'evb','books':'books','role':'role','spread':'spb','total':'totb','rest':'b2b',
   'home':'ha','opp':'oppq','team':'teamq','mates':'mates','line':'line_size','star':'star','sharp':'sharp_s','tracking':'trk_s',
   'matchup':'mu_s','core':'core_s','phase':'phase'}
for k,c in F.items(): B[c]=B[c].astype(str)
S1,S2=B.season=='2024-25',B.season=='2025-26'
def stats(m):
    a=B.pl[m&S1]; b=B.pl[m&S2]; p=B.pl[m]
    return len(a),a.mean(),len(b),b.mean(),len(p),p.mean(),p.std()/np.sqrt(max(len(p),1))
rows=[]
keys=list(F.items())
conds=[(k,c,v) for k,c in keys for v in B[c].unique() if v not in ('nan','None')]
for (k,c,v) in conds:
    m=B[c]==v; rows.append((f"{k}={v}",)+stats(m))
for (k1,c1,v1),(k2,c2,v2) in itertools.combinations(conds,2):
    if k1==k2: continue
    m=(B[c1]==v1)&(B[c2]==v2)
    if m.sum()<400: continue
    rows.append((f"{k1}={v1} & {k2}={v2}",)+stats(m))
R=pd.DataFrame(rows,columns=['filter','n24','roi24','n25','roi25','n','roi','se'])
days=B.d8.nunique()
R['per_day']=R.n/days
ok=R[(R.n24>=200)&(R.n25>=150)&(R.roi24>0.03)&(R.roi25>0.03)&(R.roi-2*R.se>0)].copy()
ok['score']=np.minimum(ok.roi24,ok.roi25)
print(f"tested {len(R)} filters (single + pairs); {len(ok)} pass: n>=200/150, ROI>3% in BOTH seasons, pooled ROI > 2 SE\n")
pd.set_option('display.width',250)
print((ok.sort_values('score',ascending=False).head(40)[['filter','n24','roi24','n25','roi25','n','roi','per_day']].assign(roi24=lambda d:(d.roi24*100).round(1),roi25=lambda d:(d.roi25*100).round(1),roi=lambda d:(d.roi*100).round(1),per_day=lambda d:d.per_day.round(1))).to_string(index=False))
# chance check: shuffle season labels within filters? simpler: how many pass if pl is shuffled
rng=np.random.default_rng(0); cnt=[]
for it in range(0):
    pl=B.pl.values.copy(); rng.shuffle(pl); Bs=B.assign(pl=pl); c_=0
    for (k,c,v) in conds:
        m=Bs[c]==v; a=Bs.pl[m&S1]; b=Bs.pl[m&S2]; p=Bs.pl[m]
        if len(a)>=200 and len(b)>=150 and a.mean()>0.03 and b.mean()>0.03 and p.mean()-2*p.std()/np.sqrt(len(p))>0: c_+=1
    cnt.append(c_)
print("chance check skipped")
R.to_pickle('scan.pkl'); ok.to_pickle('scan_ok.pkl')
