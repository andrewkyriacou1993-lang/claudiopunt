import pandas as pd, numpy as np, unicodedata, re, sys
from scipy.stats import norm as N
def nm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s)
    s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s); return ' '.join(s.split())
def ll(q,y): q=np.clip(q,.01,.99); return -(y*np.log(q)+(1-y)*np.log(1-q)).mean()
def mae(a,b): return np.abs(a-b).mean()
L=pd.read_csv('lines.csv',dtype={'date':str}); L['d8']=L.date.astype(int); L['abs_sp']=L.sp_close.abs(); L['abs_sp_o']=L.sp_open.abs()
M=pd.concat([L[['d8','home','abs_sp','abs_sp_o']].rename(columns={'home':'team'}),L[['d8','away','abs_sp','abs_sp_o']].rename(columns={'away':'team'})])
def load(tag):
    P=pd.read_csv(f'/home/claude/bu/code/out/{tag}_players.csv').merge(M.rename(columns={'d8':'date'}),on=['date','team'])
    P=P[P.act_min.notna()&(P.act_min>0)].copy(); P['p']=P.player.map(nm)
    P['grp']=np.where(P.exp_min>=28,2,np.where(P.exp_min>=18,1,0)); return P
def feat(P, col='abs_sp'): return np.maximum(P[col]-4,0)
A=load('v_imp'); C=load('ps1')
h1=A.date<20260115
coef={}
for g in (0,1,2):
    S=A[h1&(A.grp==g)]; x=feat(S); y=S.act_min-S.exp_min
    coef[g]=float((x*y).sum()/(x*x).sum())   # slope through origin
print("minutes per point of spread beyond 4 (fit Oct-mid Jan 2025-26):",{['bench','role','starter'][g]:round(c,3) for g,c in coef.items()})
def adj(P,col='abs_sp'): return P.exp_min+np.array([coef[g] for g in P.grp])*feat(P,col)
for lab,S in (('2025-26 Jan-Apr',A[~h1]),('2026-27 Nov',C)):
    big=S[S.abs_sp>=8.5]
    print(f"{lab}: minutes MAE all {mae(S.exp_min,S.act_min):.3f} -> {mae(adj(S),S.act_min):.3f} | spread 8.5+: {mae(big.exp_min,big.act_min):.3f} -> {mae(adj(big),big.act_min):.3f} | starters 8.5+ bias {(big.act_min-big.exp_min)[big.grp==2].mean():+.2f} -> {(big.act_min-adj(big))[big.grp==2].mean():+.2f}")
# against prop lines (using the OPENING spread too, since bets are placed before the close)
for tag,lab,P,lo in (('v_imp','2025-26 Jan-Apr',A,20260115),('ps1','2026-27 Nov',C,0)):
    for col in ('abs_sp','abs_sp_o'):
        P2=P.copy(); P2['f']=(adj(P2,col)/P2.exp_min.clip(lower=1)).clip(.75,1.25)
        X=pd.read_csv(f'/home/claude/bu/code/out/{tag}_props.csv'); X=X[X.actual.notna()&(X.actual!=X.line)&(X.date_us>=lo)].copy(); X['y']=(X.actual>X.line).astype(int); X['p']=X.player.map(nm)
        X=X.merge(P2[['date','p','f','abs_sp','grp','pts_proj','reb_proj','ast_proj','tpm_proj','pra_proj']].rename(columns={'date':'date_us'}),on=['date_us','p'])
        X['mu']=np.select([X.stat=='pts',X.stat=='reb',X.stat=='ast',X.stat=='tpm',X.stat=='pra'],[X.pts_proj,X.reb_proj,X.ast_proj,X.tpm_proj,X.pra_proj],np.nan); X=X[X.mu.notna()]
        sd=np.sqrt(X.mu*(1+0.08*X.mu)).clip(lower=.5)
        X['p_adj']=(X.p_model+N.cdf((X.mu*X.f-X.line-0.5)/sd)-N.cdf((X.mu-X.line-0.5)/sd)).clip(.01,.99)
        B=X[X.abs_sp>=8.5]
        out=[]
        for q,l in ((X.p_model,'model'),(X.p_adj,'adj')):
            evo=q*X.best_over-1; evu=(1-q)*X.best_under-1
            b=pd.concat([X[(evo>=.08)&(X.best_over<=6)].assign(pr=lambda x:x.best_over,win=lambda x:x.y==1,sd='o'),X[(evu>=.08)&(X.best_under<=6)].assign(pr=lambda x:x.best_under,win=lambda x:x.y==0,sd='u')]).drop_duplicates(['date_us','player','stat','sd'])
            out.append(f"{l} {len(b)} {np.where(b.win,b.pr-1,-1.).mean()*100:+.1f}%")
        print(f"{lab} [{'close' if col=='abs_sp' else 'OPEN'} spread]: props ll {ll(X.p_model,X.y):.4f}->{ll(X.p_adj,X.y):.4f} (mkt {ll(X.p_cons,X.y):.4f}) | spread 8.5+ n={len(B)} {ll(B.p_model,B.y):.4f}->{ll(B.p_adj,B.y):.4f} | EV8%: "+' / '.join(out))
