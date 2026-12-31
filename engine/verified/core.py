import numpy as np,pandas as pd,lightgbm as lgb,itertools,json
C=list(itertools.permutations(range(6),3));CI={c:i for i,c in enumerate(C)};CA=np.array(C)
norm=lambda p:p/p.sum(-1,keepdims=True)
PV=['course','est','ext','tilt','pwt','wind','wdir','wave','temp','wtemp']
def history(I,Q):
    """選手・場の過去成績。各日の特徴量には「その日より前」の結果だけを使う"""
    L=[]
    for k in range(1,7): L.append(pd.DataFrame(dict(rid=Q.rid,lane=k,pl=Q[f'pl{k}'],co=Q[f'co{k}'],rs=Q[f'rs{k}'])))
    L=pd.concat(L).merge(I[['rid','lane','day','num','st']],on=['rid','lane'])
    L['w']=(L.pl==1)*1.;L['t2']=(L.pl<=2)*1.;L['t3']=(L.pl<=3)*1.;L['n']=1.;L['inn']=(L.lane<=3)*1
    L['p']=L.pl.where(L.pl<=6,6.)
    days=np.array(sorted(I.day.unique()));out=I[['rid','lane','day','num','st']].copy();out['inn']=(out.lane<=3)*1
    prior=L.groupby('lane')[['w','t2','t3']].transform('mean') # 縮約用の枠別平均(下で学習開始前半のみ使用)
    base=L[L.day<'20260201'].groupby('lane')[['w','t2','t3']].mean()
    for keys,nm,k0 in((['num','lane'],'RL',8),(['st','lane'],'SL',50)):
        a=L.groupby(keys+['day'])[['n','w','t2','t3']].sum().reset_index().sort_values('day')
        a[['n','w','t2','t3']]=a.groupby(keys)[['n','w','t2','t3']].cumsum()
        a['d']=pd.to_datetime(a.day)
        z=out[['rid','lane','num','st','day']].copy();z['d']=pd.to_datetime(z.day);z=z.sort_values('d')
        m=pd.merge_asof(z,a.drop(columns='day').sort_values('d'),on='d',by=keys,allow_exact_matches=False,suffixes=('','_y')).set_index(['rid','lane'])
        for c in('w','t2','t3'):
            pr=m.index.get_level_values('lane').map(base[c]).values
            out[f'{nm}_{c}']=((m[c].fillna(0)+k0*pr)/(m.n.fillna(0)+k0)).reindex(pd.MultiIndex.from_frame(out[['rid','lane']])).values
    # 直近の調子: 前日までの日次集計の指数移動平均、枠の有利不利を差し引いた着順
    bl=L[L.day<'20260201'].groupby('lane').p.mean();L['res']=L.p-L.lane.map(bl)
    a=L.groupby(['num','day']).agg(res=('res','mean'),rs=('rs','mean')).reset_index().sort_values('day')
    for c,h in(('res',4),('res',15),('rs',15)): a[f'E_{c}{h}']=a.groupby('num')[c].transform(lambda x:x.ewm(halflife=h).mean())
    a['d']=pd.to_datetime(a.day);z=out[['rid','lane','num','day']].copy();z['d']=pd.to_datetime(z.day)
    m=pd.merge_asof(z.sort_values('d'),a.drop(columns=['day','res','rs']).sort_values('d'),on='d',by='num',allow_exact_matches=False).set_index(['rid','lane'])
    ix=pd.MultiIndex.from_frame(out[['rid','lane']])
    for c in('E_res4','E_res15','E_rs15'): out[c]=m[c].reindex(ix).values
    return out.drop(columns=['day','num','st','inn'])
def features(I,Q):
    R=I.copy();H=history(I,Q);R=R.merge(H,on=['rid','lane'])
    R.loc[R.ext<5,'ext']=np.nan
    for c in['nwr','lwr','n2','n3','l2','l3','m2','m3','ast']: R.loc[R[c]==0,c]=np.nan
    R=R.sort_values(['rid','lane']).reset_index(drop=True);g=R.groupby('rid')
    for c in['rank','nwr','n2','lwr','m2','ast','est','ext','wt','RL_w','RL_t3','E_res4','E_res15','E_rs15']:
        R[c+'_d']=R[c]-g[c].transform('mean');R[c+'_r']=g[c].rank()
    for c in['ast','est','ext','nwr','rank','E_res15','E_rs15']: R[c+'_in']=R[c]-g[c].shift(1)
    for c in['rank','nwr','ast','est','ext','RL_w','E_res15']: R['L1'+c]=np.repeat(R[c].values[::6],6)
    return R
HC=('RL_','SL_','E_','L1RL_w','L1E_')
def cols(R,prev,hist):
    f=[c for c in R.columns if c not in('rid','day','closed','num')]
    if not prev: f=[c for c in f if not(any(c==p or c.startswith(p+'_') for p in PV) or c in('L1est','L1ext'))]
    if not hist: f=[c for c in f if not c.startswith(HC)]
    return f
class Model:
    def __init__(s,F,par,seeds=1): s.F=F;s.seeds=seeds;s.par=dict(objective='binary',learning_rate=.05,num_leaves=31,min_data_in_leaf=200,feature_fraction=.6,bagging_fraction=.8,bagging_freq=1,verbose=-1,num_threads=2)|par;s.n=s.par.pop('n',250)
    def _fit(s,A,b):
        d=lgb.Dataset(A,b,free_raw_data=False);return [lgb.train(s.par|dict(seed=i+1),d,s.n) for i in range(s.seeds)]
    pr=staticmethod(lambda ms,A:np.mean([m.predict(A) for m in ms],0))
    def x(s,R): return R[s.F].values.astype(np.float32).reshape(-1,6,len(s.F))
    def ft(s,x,prev,cur):
        I=np.arange(len(x));ix=[s.F.index(c) for c in('nwr','ast','est','ext','rank','E_res15','RL_t3') if c in s.F];a=[x[I,cur]]
        for w in prev: a+=[w[:,None],x[I,cur][:,ix]-x[I,w][:,ix],(cur-w)[:,None]]
        return np.hstack(a).astype(np.float32)
    def fit(s,R,Y):
        x=s.x(R);d=len(s.F);s.m1=s._fit(x.reshape(-1,d),(np.arange(6)[None]==Y[:,:1]).astype(int).ravel());s.m=[]
        for st in(1,2):
            A=[];b=[]
            for c in range(6):
                J=np.where((Y[:,:st]!=c).all(1))[0];A.append(s.ft(x[J],[Y[J,q] for q in range(st)],np.full(len(J),c)));b.append((Y[J,st]==c).astype(int))
            s.m.append(s._fit(np.vstack(A),np.concatenate(b)))
        return s
    def predict(s,R):
        x=s.x(R);n=len(x);p=norm(s.pr(s.m1,x.reshape(n*6,-1)).reshape(n,6));P=np.zeros((n,120));f=lambda v:np.full(n,v)
        for i in range(6):
            o=[c for c in range(6) if c!=i];q2=norm(np.stack([s.pr(s.m[0],s.ft(x,[f(i)],f(c))) for c in o],1))
            for a,j in enumerate(o):
                o3=[c for c in o if c!=j];q3=norm(np.stack([s.pr(s.m[1],s.ft(x,[f(i),f(j)],f(c))) for c in o3],1))
                for b,k in enumerate(o3): P[:,CI[(i,j,k)]]=p[:,i]*q2[:,a]*q3[:,b]
        return P
def lab(rids,Q):
    q=Q.set_index('rid').loc[rids];return np.array([[int(z)-1 for z in t.split('|')[0].split('-')] for t in q.tri])
def score(rids,P,Q):
    q=Q.set_index('rid');h=[];cost=back=0;ll=[];w1=[]
    for r,p in zip(rids,P):
        if r not in q.index: continue
        z=q.loc[r];ref={int(v)-1 for v in json.loads(z.refund) if str(v).isdigit()};win={CI[tuple(int(v)-1 for v in t.split('-'))]:int(a) for t,a in zip(z.tri.split('|'),z.pay.split('|'))}
        first=next(iter(win));ll.append(-np.log(max(p[first],1e-6)));w1.append(C[first][0]==np.bincount(CA[:,0],p).argmax())
        t=[c for c in np.argsort(-p,kind='stable')[:5] if not ref&set(C[c])]
        if not t: continue
        k=[c for c in t if c in win];h.append(bool(k));cost+=100*len(t);back+=sum(win[c] for c in k)
    return dict(n=len(h),hits=sum(h),hit=round(100*np.mean(h),2),roi=round(100*back/cost,1),ll=round(np.mean(ll),4),win1=round(100*np.mean(w1),1)),np.array(h)
