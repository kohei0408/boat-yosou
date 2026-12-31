"""荒れそうなレースの星と、高オッズ寄りの買い目（参考）。予想の確率だけで決め、公式オッズは使わない（公開ページに載せるため）"""
from .score import *
CUT=.025;LINE=.60;N=5;SINCE=D1+' 00:00:00'   # 確率2.5%以下の組はおよそ30倍以上。基準は2025年9〜12月で決め、この時刻より後の締切だけ採点する
upset=lambda P:float(P[P<=CUT].sum())
picks=lambda P:np.argsort(-np.where(P<=CUT,P,0),kind='stable')[:N].tolist()
def total(A):
    q={r['rid']:r for r in A['Q']};O=[]
    for d in A['D'][A['D']['種別']=='最終'].to_dict('records'):
        if SINCE<d['締切']<=A['t'] and d['rid'] in q and upset(d['P'])>=LINE: O.append(dict(zip(('状態','的中','購入','払戻'),grade(picks(d['P']),q[d['rid']])))|dict(荒=max(int(v) for v in q[d['rid']]['pay'].split('|'))>=3000))
    s=summary(pd.DataFrame(O,columns=['状態','的中','購入','払戻','荒']));return s|dict(up=sum(x['荒'] for x in O),all=len(O))
