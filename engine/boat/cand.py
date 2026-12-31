"""改善候補のモデル。v6(core.Model)に変更を1つずつ足せる。verified/ の計算式は変えない"""
import os,sys
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'verified'))
from core import *
def extra(R,names):
    """同じレース内と、入力に元からある列だけで作る追加特徴量。結果は使わない"""
    R=R.copy();n=len(R)//6
    def oth(c,fn):
        v=R[c].values.astype(float).reshape(n,6);o=np.empty_like(v)
        for i in range(6):
            w=np.delete(v,i,1);o[:,i]=fn(np.where(np.isnan(w),-np.inf if fn is np.max else np.inf,w),1)
        o[~np.isfinite(o)]=np.nan;return o.ravel()
    if 'gap' in names:
        R['X_nwr_gap']=R.nwr-oth('nwr',np.max);R['X_res_gap']=R.E_res15-oth('E_res15',np.min);R['X_rl_gap']=R.RL_w-oth('RL_w',np.max)
    if 'l1' in names:
        for c in('rank','nwr','ast','E_res15'): R['X_l1d_'+c]=R[c]-R['L1'+c]
    if 'hour' in names: R['X_hour']=R.closed.str[11:13].astype(float)+R.closed.str[14:16].astype(float)/60
    if 'trend' in names: R['X_trend']=R.E_res4-R.E_res15
    if 'local' in names: R['X_local']=R.lwr-R.nwr
    if 'start' in names:
        R['X_st_gap']=R.E_rs15-oth('E_rs15',np.min);R['X_st_out']=R.E_rs15-np.roll(R.E_rs15.values.reshape(n,6),-1,1).ravel();R.loc[R.lane==6,'X_st_out']=np.nan
    return R
class CM(Model):
    def __init__(s,F,par,seeds,opt):
        s.base=list(F);s.opt=opt;s.xn=opt.get('feat',[]);super().__init__(F,par|opt.get('par',{}),seeds)
    def _fit(s,A,b,w=None):
        k={'categorical_feature':[s.F.index('st')]} if s.opt.get('cat') else {}
        d=lgb.Dataset(A,b,weight=w,free_raw_data=False,**k);return [lgb.train(s.par|dict(seed=i+1),d,s.n) for i in range(s.seeds)]
    def fit(s,R,Y):
        R=extra(R,s.xn);s.F=s.base+[c for c in R if c.startswith('X_')];x=s.x(R);d=len(s.F);W=None
        if s.opt.get('half'):
            t=pd.to_datetime(R.day.iloc[::6]);W=.5**((t.max()-t).dt.days.values/s.opt['half'])
        s.m1=s._fit(x.reshape(-1,d),(np.arange(6)[None]==Y[:,:1]).astype(int).ravel(),None if W is None else np.repeat(W,6));s.m=[]
        for st in(1,2):
            A=[];b=[];w=[]
            for c in range(6):
                J=np.where((Y[:,:st]!=c).all(1))[0];A.append(s.ft(x[J],[Y[J,q] for q in range(st)],np.full(len(J),c)));b.append((Y[J,st]==c).astype(int))
                if W is not None: w.append(W[J])
            s.m.append(s._fit(np.vstack(A),np.concatenate(b),np.concatenate(w) if w else None))
        return s
    def ft(s,x,prev,cur):
        if not s.opt.get('ft'): return super().ft(x,prev,cur)
        I=np.arange(len(x));ix=[s.F.index(c) for c in('nwr','ast','est','ext','rank','E_res15','RL_t3','n3','l3','m3','E_rs15','RL_t2','lwr') if c in s.F];a=[x[I,cur]]
        for w in prev: a+=[w[:,None],x[I,cur][:,ix]-x[I,w][:,ix],(cur-w)[:,None],x[I,w][:,ix]]
        return np.hstack(a).astype(np.float32)
    def predict(s,R):
        if getattr(s,'tab',None) is not None: R=attach(R,s.tab)
        P=super().predict(extra(R,s.xn));T=s.opt.get('T')
        return P if not T else retemp(P,T)
def attach(R,tab):
    """前日までの結果で作った今日のモーター特徴量を付ける。選手が替わった艇は欠損にする"""
    c=[x for x in tab if x.startswith('X_')];z=tab.set_index(['rid','lane']).reindex(pd.MultiIndex.from_frame(R[['rid','lane']]));v=z[c].to_numpy(float).copy();v[z.num.to_numpy()!=R.num.to_numpy()]=np.nan
    if np.isnan(v).all(): raise ValueError('モーター特徴量がない')
    return pd.concat([R,pd.DataFrame(v,index=R.index,columns=c)],axis=1)
def retemp(P,T):
    """1着確率だけを p^T で補正（条件付きの2・3着確率はそのまま）"""
    p=np.stack([P[:,CA[:,0]==i].sum(1) for i in range(6)],1);q=norm(np.maximum(p,1e-12)**T);return P*(q/np.maximum(p,1e-12))[:,CA[:,0]]
