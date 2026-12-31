"""朝の準備: 当日の番組表が出るのを待ち、前日までの結果から当日のモーターの表を作ってモデルに付ける（学習はしない）"""
import sys,time,urllib.request,urllib.error,pickle
from .score import *
from .motor import add,numbers
from core import features
from prep import results
W=os.path.join(ROOT,'models');URL='https://boatraceopenapi.github.io/api/v1/today.json'
def program(wait=300):
    """日付が当日になった番組表だけを保存する。未更新なら5分おきに確かめる（変化がなければ本文は来ない）"""
    tag=None
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(URL,headers={'If-None-Match':tag} if tag else {}),timeout=60) as r: b=r.read();tag=r.headers.get('ETag')
            f=os.path.join(ROOT,'data','today_copy.json');open(f+'.tmp','wb').write(b);I,_=parse(f+'.tmp')
            if I and all(x['day']==DAY for x in I): os.replace(f+'.tmp',f);print(now(),'番組表',len(I)//6,'レース',flush=True);return
            print(now(),'番組表はまだ前の日のもの',flush=True)
        except urllib.error.HTTPError as e: print(now(),'番組表','変化なし' if e.code==304 else repr(e),flush=True)
        except Exception as e: print(now(),'番組表を取れない',repr(e),flush=True)
        if now()[:10]>D1: raise SystemExit('当日が終わった')
        time.sleep(wait)
def table():
    f=os.path.join(ROOT,'data','today_copy.json');I=pd.DataFrame(parse(f)[0]);assert (I.day==DAY).all()
    I0=pd.read_pickle(os.path.join(V,'inputs.pkl'));Q=results(V);assert I0.day.max()<DAY and Q.day.max()<DAY
    mo=pd.concat([pd.read_pickle(os.path.join(ROOT,'data','motor_no.pkl')),numbers([f])]).drop_duplicates(['rid','lane'])
    T=add(features(pd.concat([I0,I]),Q),Q,mo);tab=T[T.day==DAY][['rid','lane','num']+[c for c in T if c.startswith('X_')]].reset_index(drop=True);assert len(tab)==len(I)
    tab.to_pickle(os.path.join(W,'motor_tab.pkl'));a=json.load(open(os.path.join(W,'active.json'),encoding='utf-8'))
    for n in(a['file'],a.get('file1')):
        if not n: continue
        p=os.path.join(W,n);m=pickle.load(open(p,'rb'));m.tab=tab;pickle.dump(m,open(p+'.tmp','wb'));os.replace(p+'.tmp',p)
    try: from .shadow import morning as sh;sh(I)
    except Exception as e: print(now(),'並走の表を作れない（今の予想には影響なし）',repr(e),flush=True)
    print(now(),'モーターの表',len(tab)//6,'レース 履歴なし',int((tab.X_Mn==0).sum()),'艇',flush=True)
if __name__=='__main__':
    if '--table' not in sys.argv: program()
    table()
