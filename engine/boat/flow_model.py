"""直前ありモデルに「当日の流れ（同じ選手の今日の前走）」を少しだけ混ぜる。
前走は、締切の45分以上前に締め切ったレースの結果だけを使う。計算できない時は、混ぜる前の予想をそのまま返す"""
from .cand import *
from prep import parse
GAP=45;ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE={1:2.1,2:3.2,3:3.4,4:3.6,5:4.1,6:4.5}
def prev(I,Q):
    """今日の各選手の前走。戻り値: rid,lane ごとの res（着順−枠の平均＋実力の補正。小さいほど良い）と着順・レース番号"""
    X=I[['rid','lane','day','num','closed','nwr']].copy();X.loc[X.nwr==0,'nwr']=np.nan;X['nd']=X.nwr-X.groupby('rid').nwr.transform('mean')
    L=pd.concat([pd.DataFrame(dict(rid=Q.rid,lane=k,pl=Q[f'pl{k}'])) for k in range(1,7)]);X=X.merge(L,on=['rid','lane'],how='left').reset_index(drop=True);X['c']=pd.to_datetime(X.closed);X['pl']=X.pl.astype(float)
    X['res']=X.pl.where(X.pl<=6,6.).where(X.pl.notna())-X.lane.map(BASE)+.35*X.nd.fillna(0)
    p=X[X.res.notna()][['day','num','c','res','pl','rid','lane']].rename(columns=dict(c='pc',res='pres',pl='ppl',rid='prid',lane='plane'))
    z=X.reset_index()[['index','day','num','c']].merge(p,on=['day','num']);z=z[(z.c-z.pc)>=pd.Timedelta(minutes=GAP)].sort_values('pc').groupby('index').last()
    for c in('pres','ppl','prid','plane'): X[c]=z[c].reindex(X.index)
    return X[['rid','lane','pres','ppl','prid','plane']]
def shift(P,T,w):
    """T: (n,6) の前走 res（なければ0）。w: 1着(良い,悪い), 2・3着(良い,悪い)"""
    T=np.clip(np.nan_to_num(np.asarray(T,float)),-3,3);h,l=np.maximum(-T,0),np.maximum(T,0);a=w[0]*h+w[1]*l;b=w[2]*h+w[3]*l
    L=np.log(np.maximum(P,1e-9))+a[:,CA[:,0]]+b[:,CA[:,1]]+b[:,CA[:,2]];return norm(np.exp(L-L.max(1,keepdims=True)))
class FM(CM):
    def __init__(s,base,w): s.__dict__.update(base.__dict__);s.w=[float(v) for v in w]
    def base(s,R): return CM.predict(s,R)
    def predict(s,R):
        P=CM.predict(s,R)
        try:
            I,Q=parse(os.path.join(ROOT,'verified','today.json'))
            if not Q: return P
            z=prev(pd.DataFrame(I),pd.DataFrame(Q)).set_index(['rid','lane']).pres.reindex(pd.MultiIndex.from_frame(R[['rid','lane']])).to_numpy(float).reshape(-1,6);N=shift(P,z,s.w)
            assert N.shape==P.shape and np.isfinite(N).all() and np.allclose(N.sum(1),1,atol=1e-6);return N
        except Exception as e: print('当日の流れを計算できないため、混ぜずに続行:',repr(e),flush=True);return P
