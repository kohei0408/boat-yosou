"""参考: 合計確率45%以上のレースを買う見方（BACK5までは7点、その後は5点）。保存済みの120通りの確率から選ぶだけで、主要指標の5点は変えない"""
from .score import *
LINE=.45;K=7;SINCE=BACK5=D1+' 00:00:00'   # 基準を決めた時刻。これより後に締め切るレースだけを採点する
def kof(cl): return K if SINCE<cl<=BACK5 else 5   # 見せる点数。5点に戻す前に締め切ったレースは7点のまま残す
def rows(A):
    """(これから, 採点) 。更新で置き換わった前の最終予想（旧最終）は使わない。採点は最終予想だけを使う"""
    D=A['D'];D=D[D['種別'].isin(['仮','最終'])].sort_values('種別',key=lambda s:s=='仮',kind='stable').drop_duplicates('rid').sort_values(['締切','rid']);D=D[D['合計確率']>=LINE];q={r['rid']:r for r in A['Q']};nx=[];G=[]
    for d in D.to_dict('records'):
        t=np.argsort(-d['P'],kind='stable')[:kof(d['締切'])].tolist();d['七点']=['-'.join(str(z+1) for z in C[c]) for c in t]
        if d['締切']>A['t']: nx.append(d)
        elif d['締切']>SINCE and d['種別']=='最終':
            z=q.get(d['rid']);s,h,c,b=grade(t,z) if z else ('結果待ち',False,0,0);G.append(d|dict(状態=s,的中=h,購入=c,払戻=b,結果=z['tri'] if z else '',払戻金=z['pay'] if z else ''))
    return nx,G
def total(G,k=None): return summary(pd.DataFrame([g for g in G if g['状態']!='結果待ち' and (k is None or len(g['七点'])==k)],columns=['状態','的中','購入','払戻']))
def removed(D):
    """前の予想（仮・更新前）で見せていたのに、今の最終予想で外れた組。点数はその時に見せていた数で数える"""
    def shown(d): n=kof(d['締切']) if d['合計確率']>=LINE else 5;return ['-'.join(str(z+1) for z in C[c]) for c in np.argsort(-d['P'],kind='stable')[:n]]
    o={}
    for r,g in D.sort_values('予想時刻',kind='stable').groupby('rid'):
        L=g.to_dict('records');f=[d for d in L if d['種別']=='最終']
        if not f: continue
        now_=shown(f[0]);x=[]
        for d in L:
            if d['種別']!='最終': x+=[c for c in shown(d) if c not in now_ and c not in x]
        if x: o[r]=x
    return o
