"""今日の予想ループ。使い方: python live.py（1回） / python live.py --loop（3分ごと、全レース採点まで）
予想は追記のみ。締切後の予想は保存しない。結果は予想の保存後に別処理で読む。"""
from core import *
from prep import parse,results
import sys,os,time,urllib.request,urllib.error,datetime as dt,hashlib,pickle
import socket;socket.setdefaulttimeout(60)  # 通信が固まってループが止まるのを防ぐ
JST=dt.timezone(dt.timedelta(hours=9));now=lambda:dt.datetime.now(JST)
URL='https://boatraceopenapi.github.io/api/v1/today.json';PF='predictions_today.csv';MF='models_today.pkl'
par=dict(num_leaves=15,learning_rate=.04,n=450);f=lambda c:'-'.join(str(z+1) for z in C[c])
I0=pd.read_pickle('inputs.pkl');Q0=results();DAY=open('../day.txt').read().strip()
def models():
    if os.path.exists(MF): return pickle.load(open(MF,'rb'))
    R=features(I0,Q0);R=R[R.rid.isin(set(Q0.rid))];full=R.groupby('rid').ext.transform('count')==6;M={}
    for pv,a in((1,R[full]),(0,R)): M[pv]=Model(cols(R,pv,1),par,2).fit(a,lab(a.rid.to_numpy(object)[::6],Q0))
    pickle.dump(M,open(MF,'wb'));return M
AF='../models/active.json'
def active(M):
    """改善で採用されたモデルがあれば読む。読めなければv6のまま続ける"""
    try:
        if not os.path.exists(AF): return 'v6',M
        d=json.load(open(AF,encoding='utf-8'))
        if active.c[0]!=d['ver']:
            sys.path.append(os.path.abspath('..')) if os.path.abspath('..') not in sys.path else None
            active.c=(d['ver'],{0:pickle.load(open(os.path.join('../models',d['file']),'rb')),1:pickle.load(open(os.path.join('../models',d['file1']),'rb')) if d.get('file1') else M[1]});active.v1=d.get('ver1','v6');print('モデル切替:',d['ver'],flush=True)
        return active.c
    except Exception as e: print('採用モデルを読めないためv6で継続:',repr(e),flush=True);return 'v6',M
active.c=(None,None);active.v1='v6'
def fetch():
    """変化があった時だけ取得する（未変更なら304で本文は来ない）"""
    q=urllib.request.Request(URL,headers={'If-None-Match':fetch.tag} if fetch.tag and os.path.exists('today.json') else {})
    try:
        with urllib.request.urlopen(q,timeout=60) as r: b=r.read();tag=r.headers.get('ETag')
    except urllib.error.HTTPError as e:
        if e.code==304: return
        raise
    json.loads(b);open('today.json.tmp','wb').write(b);os.replace('today.json.tmp','today.json');fetch.tag=tag
fetch.tag=None
ihash=lambda I,r:hashlib.sha256(I[I.rid==r].to_csv(index=False).encode()).hexdigest()[:16]
def used():
    """各レースの最後の最終予想（更新を含む）に使った入力のhash"""
    if not os.path.exists('model_log.csv'): return {}
    G=pd.read_csv('model_log.csv',dtype=str);G=G[G['種別'].isin(['最終','更新'])];return dict(zip(G.rid,G['入力hash']))
def step(M,ver='v6',M0=None):
    fetch();I,Q=parse('today.json');I=pd.DataFrame(I);Q=pd.DataFrame(Q)
    today=now().strftime('%Y%m%d');assert (I.day==today).all(),'today.jsonの日付が今日ではない';assert today==DAY,'このフォルダの日付ではない';assert Q0.day.max()<today;assert I0.day.max()<today
    old=pd.read_csv(PF,dtype=str) if os.path.exists(PF) else pd.DataFrame(columns=['rid','種別'])
    # --- 予想（Qは渡さない。履歴は前日までのQ0のみ） ---
    t=now().strftime('%Y-%m-%d %H:%M:%S');lim=(now()+dt.timedelta(minutes=15)).strftime('%Y-%m-%d %H:%M:%S')
    done={(a,b) for a,b in zip(old.rid,old['種別'])};pre=I.groupby('rid').ext.apply(lambda x:(x>5).sum()==6)
    want=[];last=used()
    for r,c in I.groupby('rid').closed.first().items():
        if c<=t: continue
        if (r,'最終') in done:  # 締切前に直前情報が届いた・変わった時は、消さずに「更新」を追記する
            if pre[r] and r in last and last[r]!=ihash(I,r): want.append((r,'更新',1))
            continue
        if pre[r] or (dt.datetime.strptime(c,'%Y-%m-%d %H:%M:%S')-now().replace(tzinfo=None)).total_seconds()<360: want.append((r,'最終',int(pre[r])))
        elif (r,'仮') not in done: want.append((r,'仮',0))
    new=[]
    if want:
        R=features(pd.concat([I0,I]),Q0)
        for pv in(0,1):
            w=[x for x in want if x[2]==pv]
            if not w: continue
            a=R[R.rid.isin([x[0] for x in w])];
            try: P=M[pv].predict(a);assert np.isfinite(P).all() and np.allclose(P.sum(1),1,atol=1e-6)
            except Exception as e:
                if ver=='v6': raise
                print('採用モデルで計算エラー、v6に戻す:',repr(e),flush=True);os.replace(AF,AF+'.failed');ver='v6';M=M0;P=M[pv].predict(a)
            K={x[0]:x[1] for x in w}
            for r,p in zip(a.rid.to_numpy(object)[::6],P):
                o=np.argsort(-p,kind='stable')[:5];w1=np.bincount(CA[:,0],p)
                new.append(dict(rid=r,種別=K[r],予想時刻=now().strftime('%Y-%m-%d %H:%M:%S'),締切=I[I.rid==r].closed.iloc[0],場=int(r[9:11]),R=int(r[12:]),直前情報=pv,買い目=' / '.join(map(f,o)),合計確率=round(p[o].sum(),4),本命=int(w1.argmax()+1),本命1着確率=round(w1.max(),4),確率='|'.join(f'{v:.5f}' for v in p)))
        s=now().strftime('%Y-%m-%d %H:%M:%S');new=[x for x in new if x['予想時刻']<x['締切'] and s<x['締切']]  # 保存直前にも締切を確認
        if new:  # 既存行を書き換えず、末尾への追記だけにする
            z=pd.DataFrame(new)
            if os.path.exists(PF): z[list(old.columns)].to_csv(PF,mode='a',header=False,index=False,encoding='utf-8',lineterminator='\n')
            else: z.to_csv(PF,index=False,encoding='utf-8-sig',lineterminator='\n')
            G=pd.DataFrame([dict(rid=x['rid'],種別=x['種別'],予想時刻=x['予想時刻'],モデル版=(active.v1 if ver!='v6' else 'v6')+'-直前情報あり' if x['直前情報'] else ver+'-直前情報なし',取得時刻=t,入力hash=ihash(I,x['rid'])) for x in new])
            G.to_csv('model_log.csv',mode='a',header=not os.path.exists('model_log.csv'),index=False,encoding='utf-8',lineterminator='\n')
    # --- 採点（保存済み予想を読み直してから結果と照合） ---
    msg=f'{t} 新規予想{len(new)}'
    if len(Q) and os.path.exists(PF):
        D=pd.read_csv(PF,dtype=str)
        for kind in('最終','仮'):
            d=D[(D['種別']==kind)&D.rid.isin(set(Q.rid))]
            if len(d): msg+=f" / {kind} {score(d.rid.values,np.array([[float(v) for v in s.split('|')] for s in d['確率']]),Q)[0]}"
    print(msg,flush=True);return I.closed.max()
if __name__=='__main__':
    M=models()
    while True:
        try: ver,A=active(M);last=step(A,ver,M)
        except Exception as e: print('エラー、次の周期で再試行:',repr(e),flush=True);last='9'
        if '--loop' not in sys.argv or now().strftime('%H%M')>'2330': break
        time.sleep(60)
