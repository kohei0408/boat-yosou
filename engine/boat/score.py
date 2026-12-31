"""採点。REQUIREMENTS 2章の例外（返還・同着・中止・予想漏れ）を扱う"""
import json,os,datetime as dt
import numpy as np,pandas as pd
from .cand import CI,C,CA
from prep import parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));V=os.path.join(ROOT,'verified')
DAY=open(os.path.join(ROOT,'day.txt')).read().strip();D1=f'{DAY[:4]}-{DAY[4:6]}-{DAY[6:]}';JD=f'{DAY[:4]}年{int(DAY[4:6])}月{int(DAY[6:])}日'
START=D1+' 00:00:00';BAR=.395   # その日の全レースが対象。間に合わなければ予想漏れに数える
BASE=[CI[c] for c in[(0,1,2),(0,1,3),(0,2,1),(0,2,3),(0,3,1)]]
JST=dt.timezone(dt.timedelta(hours=9));now=lambda:dt.datetime.now(JST).strftime('%Y-%m-%d %H:%M:%S')
def wilson(k,n,z=1.96):
    if not n: return (float('nan'),)*3
    p=k/n;c=(p+z*z/2/n)/(1+z*z/n);w=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n);return p*100,(c-w)*100,(c+w)*100
def grade(picks,z):
    """picks=上位5点の番号。戻り値: 状態,的中,購入額,払戻額。同着は払戻のある組のどれでも的中"""
    ref={int(v)-1 for v in json.loads(z['refund']) if str(v).isdigit()}
    win={CI[tuple(int(v)-1 for v in t.split('-'))]:int(a) for t,a in zip(z['tri'].split('|'),z['pay'].split('|'))}
    t=[c for c in picks if not ref&set(C[c])]
    if not t: return '全点返還',False,0,0
    k=[c for c in t if c in win];return ('返還あり' if ref else '採点'),bool(k),100*len(t),sum(win[c] for c in k)
def preds():
    D=pd.read_csv(os.path.join(V,'predictions_today.csv'),dtype=str);D['P']=[np.array([float(v) for v in s.split('|')]) for s in D['確率']]
    D['top']=[np.argsort(-p,kind='stable')[:5].tolist() for p in D.P];D['合計確率']=D['合計確率'].astype(float);D['直前情報']=D['直前情報'].astype(float).astype(int)
    D['モデル版']=np.where(D['直前情報']==1,'v6-直前情報あり','v6-直前情報なし')
    f=os.path.join(V,'model_log.csv')
    if os.path.exists(f):
        G=pd.read_csv(f,dtype=str).drop_duplicates(['rid','種別','予想時刻']).set_index(['rid','種別','予想時刻'])['モデル版'];D['モデル版']=[G.get((a,b,c),m) for a,b,c,m in zip(D.rid,D['種別'],D['予想時刻'],D['モデル版'])]
    # 締切前の「更新」があれば、最後の1件を最終予想として扱う。元の最終予想もファイルには残る
    D['保存種別']=D['種別'];u=D['種別'].isin(['最終','更新']);z=D[u].drop_duplicates('rid',keep='last').index;D.loc[u,'種別']='旧最終';D.loc[z,'種別']='最終'
    return D
def scores(D,Q):
    """保存済み予想だけを、保存された順位のまま採点する"""
    q={r['rid']:r for r in Q};O=[]
    for d in D.to_dict('records'):
        z=q.get(d['rid'])
        if z is None: continue
        s,h,c,b=grade(d['top'],z);_,ah,ac,ab=grade(BASE,z);first=CI[tuple(int(v)-1 for v in z['tri'].split('|')[0].split('-'))]
        p1=np.bincount(CA[:,0],d['P'],6)
        O.append({k:d[k] for k in('rid','種別','締切','場','R','直前情報','モデル版','合計確率','本命','本命1着確率','買い目')}|dict(状態=s,的中=h,購入=c,払戻=b,固定的中=ah,固定購入=ac,固定払戻=ab,結果=z['tri'],払戻金=z['pay'],
            ll3=-np.log(max(d['P'][first],1e-6)),ll1=-np.log(max(p1[C[first][0]]/p1.sum(),1e-6)),本命的中=int(C[first][0])==int(p1.argmax()),厳選=d['合計確率']>=BAR))
    return pd.DataFrame(O)
def load(path=None):
    path=path or os.path.join(V,'today.json');I,Q=parse(path);I=pd.DataFrame(I);R=I.groupby('rid').agg(closed=('closed','first'),st=('st','first'),rn=('rn','first')).reset_index();return I,Q,R
def summary(S,pre=''):
    s=S[S['状態']!='全点返還'] if len(S) else S
    n=len(s);k=int(s[pre+'的中'].sum()) if n else 0;p,a,b=wilson(k,n);c=s[pre+'購入'].sum() if n else 0
    return dict(n=n,hits=k,hit=p,lo=a,hi=b,roi=100*s[pre+'払戻'].sum()/c if c else float('nan'))
def missed(D,R,t):
    fin=set(D[D['種別']=='最終'].rid);return R[(R.closed>START)&(R.closed<=t)&~R.rid.isin(fin)]
