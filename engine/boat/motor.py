"""モーター別の履歴特徴量。各日の値には「その日より前」の結果と展示だけを使う"""
import glob,json,os
from .cand import *
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));V=os.path.join(ROOT,'verified')
def numbers(files):
    O=[]
    for f in files:
        for s,S in json.load(open(f,encoding='utf-8'))['programs']['stadiums'].items():
            for rn,r in S['races'].items():
                d=r['date'].replace('-','')
                for k,a in (r.get('racers') or {}).items(): O.append((f'{d}_{int(s):02d}_{int(rn):02d}',int(k),a.get('motor_number')))
    return pd.DataFrame(O,columns=['rid','lane','mo']).drop_duplicates(['rid','lane'])
def prior(key,day,val,hl,k0):
    """キーごとの指数減衰平均（0へ縮約）。当日分を足す前の状態を返す。日数は暦日"""
    g=pd.DataFrame(dict(k=key,d=day,v=val));a=g.groupby(['k','d']).v.agg(['sum','count']).reset_index().sort_values(['k','d'])
    K=a.k.to_numpy(object);Dd=a.d.to_numpy();s,c=a['sum'].to_numpy(float),a['count'].to_numpy(float);out=np.zeros(len(a));nn=np.zeros(len(a));p=None;S=N=0.;l=0
    for i in range(len(a)):
        if K[i]!=p: p=K[i];S=N=0.;l=Dd[i]
        w=.5**((Dd[i]-l)/hl);S*=w;N*=w;l=Dd[i];out[i]=S/(N+k0);nn[i]=N;S+=s[i];N+=c[i]
    ix=pd.MultiIndex.from_arrays([a.k,a.d]);q=pd.MultiIndex.from_arrays([g.k,g.d]);j=ix.get_indexer(q);return out[j],nn[j]
def add(R,Q,mo):
    """R: features()の出力。X_M*列を足して返す"""
    R=R.merge(mo,on=['rid','lane'],how='left').sort_values(['rid','lane']).reset_index(drop=True)
    L=pd.concat([pd.DataFrame(dict(rid=Q.rid,lane=k,pl=Q[f'pl{k}'])) for k in range(1,7)]);R=R.merge(L,on=['rid','lane'],how='left')
    pl=R.pl.where(R.pl<=6,6.).where(R.pl.notna());d=pd.to_datetime(R.day);R['_d']=(d-d.min()).dt.days
    # 着順から、枠・選手の勝率・級別で説明できる分を引く（係数は1月だけで決める）
    X=np.column_stack([(R.lane==i).astype(float) for i in range(1,7)]+[R.nwr_d.fillna(0),R['rank_d'].fillna(0)]);m=(R.day<'20260201')&pl.notna()
    b=np.linalg.lstsq(X[m],pl[m].astype(float),rcond=None)[0];res=pl-X@b
    ex=R.ext-R.groupby('rid').ext.transform('mean');lb=ex[R.day<'20260201'].groupby(R.lane[R.day<'20260201']).mean();ex=(ex-R.lane.map(lb)).clip(-.4,.4)
    # 年1回のモーター入替を検出（場の2連対率がほぼ全員未設定になる日）し、番号の履歴を切る
    z=R.assign(z=R.m2.isna()).groupby(['st','day']).z.mean().reset_index();z['new']=(z.z>.8)&~(z.groupby('st').z.shift(1).fillna(1)>.8);z['ep']=z.groupby('st').new.cumsum();R=R.merge(z[['st','day','ep']],on=['st','day'])
    key=R.st.astype(int).astype(str)+'_'+R.ep.astype(int).astype(str)+'_'+R.mo.fillna(-1).astype(int).astype(str);dd=R._d.to_numpy()
    R['X_Mres30'],R['X_Mn']=prior(key,dd,res,30,10);R['X_Mres120'],_=prior(key,dd,res,120,20);R['X_Mext30'],_=prior(key,dd,ex,30,8)
    ky=key+'_'+R.num.astype(str);R['X_Mnow'],_=prior(ky,dd,res,5,4);R['X_Mnowext'],_=prior(ky,dd,ex,5,2)   # 同じ選手×同じモーターの今節（前日まで）
    R['X_Rext60'],_=prior(R.num.astype(str),dd,ex,60,10);R['X_Mup']=R.X_Mres30-R.X_Mres120
    g=R.groupby('rid')
    for c in('X_Mres30','X_Mext30','X_Mnow','X_Mnowext'): R[c+'_d']=R[c]-g[c].transform('mean');R[c+'_l1']=R[c]-np.repeat(R[c].values[::6],6)
    return R.drop(columns=['pl','_d','ep','mo'])
