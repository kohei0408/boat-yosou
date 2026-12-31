"""結果の3連単が何番人気だったか（目安）。締切前に保存した公式オッズのうち、当たりの組だけを確定した払戻に置き換えて順位を数える。
オッズの値そのものは公開ページに出さない。オッズを取れなかったレースは出さない"""
from .score import *
def rank(o,k,pay):
    o=np.asarray(o,float).copy();o[k]=pay/100;return 1+int(((o>0)&(o<o[k])).sum())
def table(Q):
    f=os.path.join(ROOT,'data','odds_today.csv')
    if not os.path.exists(f): return {}
    U=pd.read_csv(f,dtype={'rid':str}).sort_values(['rid','回']);O={}
    U['o']=[np.array([float(x) for x in s.split('|')]) for s in U['オッズ']];U=U[[(o>0).sum()>=20 for o in U.o]].drop_duplicates('rid',keep='last').set_index('rid').o
    for z in Q:
        if z['rid'] in U.index and z['tri'] and z['pay']: O[z['rid']]=rank(U[z['rid']],CI[tuple(int(v)-1 for v in z['tri'].split('|')[0].split('-'))],float(z['pay'].split('|')[0]))
    return O
