"""PCなしで1日分の予想を動かす。GitHub Actions から呼ぶ。
engine/ と base/ から作業フォルダを組み立て、締切前の予想を追記し、画面を gh-pages に出す。
予想の計算は engine/ のまま変えない。公式サイトのオッズと足のタイムは取得しない。"""
import os,sys,time,json,lzma,shutil,glob,gzip,threading,subprocess,datetime as dt,urllib.request,urllib.error
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));E=os.environ.get
WORK=os.path.abspath(E('WORK',os.path.join(HERE,'work')));SITE=os.path.abspath(E('SITE',os.path.join(HERE,'site')));HIST=os.path.abspath(E('HIST',os.path.join(HERE,'hist')))
LIMIT=float(E('LIMIT_MIN','300'))*60;GAP=float(E('GAP_SEC','400'));T0=time.time();PUSH=E('PUSH','1')=='1'
JST=dt.timezone(dt.timedelta(hours=9));now=lambda:dt.datetime.now(JST);say=lambda *a:print(now().strftime('%H:%M:%S'),*a,flush=True)
DAY=now().strftime('%Y%m%d');LAST='20261230';W=lambda *a:os.path.join(WORK,*a);KEEP=dict(predictions='verified/predictions_today.csv',log='verified/model_log.csv',why='data/why.json')
ST=os.path.join(SITE,'state',DAY)
def archive(day):
    """終わった日の番組と結果。1日1回だけ取り、圧縮して残す"""
    f=os.path.join(HIST,day+'.json.gz')
    if not os.path.exists(f):
        with urllib.request.urlopen(f'https://boatraceopenapi.github.io/api/v1/{day[:4]}/{day}.json',timeout=90) as r: b=r.read()
        json.loads(b);gzip.open(f+'.tmp','wb').write(b);os.replace(f+'.tmp',f);time.sleep(1)
    o=W('verified','raw',day+'.json');open(o,'wb').write(gzip.open(f).read());return o
def build():
    """作業フォルダを作り、base の翌日から昨日までの結果を足す"""
    import pandas as pd
    shutil.rmtree(WORK,ignore_errors=True);shutil.copytree(os.path.join(HERE,'engine'),WORK,ignore=shutil.ignore_patterns('__pycache__'))
    for d in('verified/raw','data','reports','share'): os.makedirs(W(d),exist_ok=True)
    os.makedirs(HIST,exist_ok=True);open(W('day.txt'),'w').write(DAY)
    for f in glob.glob(os.path.join(HERE,'base','**','*.xz'),recursive=True):
        o=W(os.path.relpath(f,os.path.join(HERE,'base'))[:-3]);os.makedirs(os.path.dirname(o),exist_ok=True);open(o,'wb').write(lzma.open(f).read())
    sys.path[:0]=[WORK,W('verified')];from prep import parse;from boat.motor import numbers
    N=[pd.read_pickle(W('verified','inputs.pkl'))];fs=[];d=dt.datetime.strptime(LAST,'%Y%m%d')+dt.timedelta(days=1)
    while d.strftime('%Y%m%d')<DAY:
        x=d.strftime('%Y%m%d');d+=dt.timedelta(days=1)
        try: f=archive(x)
        except urllib.error.HTTPError as e:
            if e.code!=404: raise
            say('その日の記録がない',x);continue
        i,q=map(pd.DataFrame,parse(f));i=i[i.day==x] if len(i) else i
        if not len(i): continue
        N.append(i);fs.append(f)
        if len(q): q[q.day==x].to_pickle(W('verified',f'results_{x}.pkl'))
    if fs:
        I=pd.concat(N,ignore_index=True).drop_duplicates(['rid','lane']);I.to_pickle(W('verified','inputs.pkl'))
        M=pd.concat([pd.read_pickle(W('data','motor_no.pkl')),numbers(fs)]).drop_duplicates(['rid','lane']);M.to_pickle(W('data','motor_no.pkl'))
    say('準備',DAY,'足した日数',len(fs))
def program():
    """当日の番組表が出るまで待つ。出なければ次の起動に任せる"""
    from boat.score import parse
    while True:
        try:
            with urllib.request.urlopen('https://boatraceopenapi.github.io/api/v1/today.json',timeout=60) as r: b=r.read()
            f=W('data','today_copy.json');open(f+'.tmp','wb').write(b);I,_=parse(f+'.tmp')
            if I and all(x['day']==DAY for x in I): os.replace(f+'.tmp',f);say('番組表',len(I)//6,'レース');return True
        except Exception as e: say('番組表を取れない',repr(e))
        if time.time()-T0>1500: return False
        time.sleep(300)
def git(*a): return subprocess.run(['git',*a],cwd=SITE,check=True,capture_output=True,text=True,encoding='utf-8').stdout
def keep():
    os.makedirs(ST,exist_ok=True)
    for f in KEEP.values():
        if os.path.exists(W(f)): b=open(W(f),'rb').read();open(os.path.join(ST,os.path.basename(f)),'wb').write(b)
def publish(done=False):
    env=os.environ|{'PYTHONUTF8':'1'}
    subprocess.run([sys.executable,'-W','ignore','-m','boat.share'],cwd=WORK,check=True,env=env)
    subprocess.run([sys.executable,os.path.join(HERE,'cloud','app.py'),WORK,SITE,DAY],check=True,env=env);keep()
    if done: open(os.path.join(ST,'done'),'w').write(now().isoformat())
    for d in sorted(os.listdir(os.path.join(SITE,'state')))[:-3]: shutil.rmtree(os.path.join(SITE,'state',d))   # 長期の記録は main の records/ に残す
    if PUSH: git('add','-A');git('commit','--amend','-q','-m',f'{DAY} {now():%H:%M}','--allow-empty');git('push','-q','-f','origin','HEAD:gh-pages')
    say('公開');publish.t=time.time()
publish.t=0
def main():
    if os.path.exists(os.path.join(ST,'done')): say('今日の分は終わっている');return
    build()
    for k,f in KEEP.items():
        s=os.path.join(ST,os.path.basename(f))
        if os.path.exists(s): shutil.copy2(s,W(f));say('続きから',k)
    if not program(): say('今日の番組表がまだない');return
    from boat import morning,report;morning.table()
    sys.argv=['runner.py'];os.chdir(W('verified'));import live;M=live.models();old=None;th=None;err=[]
    def job(d):
        try: publish(d)
        except Exception as e: err.append(1);say('公開に失敗、次に再試行',getattr(e,'stderr',None) or repr(e))
    while True:
        try: v,A=live.active(M);live.step(A,v,M)
        except Exception as e: say('予想のエラー、次の周期で再試行',repr(e))
        t=now().strftime('%Y-%m-%d %H:%M:%S');fin=False;k=None
        try:
            busy=th is not None and th.is_alive()
            if not busy:
                report.sync();a=report.collect();R=a['R'];k=(len(a['F']),len(a['D']),int((R.closed<=t).sum()));late=(now()-dt.timedelta(minutes=90)).strftime('%Y-%m-%d %H:%M:%S')
                fin=not (R.closed>t).any() and (not len(a['wait']) or R.closed.max()<late)
                if err: old=None;err.clear()
                if not fin and k!=old and time.time()-publish.t>=GAP: old=k;publish.t=time.time();th=threading.Thread(target=job,args=(False,));th.start()
        except Exception as e: say('集計のエラー、次の周期で再試行',repr(e))
        if fin or time.time()-T0>LIMIT or now().strftime('%Y%m%d')!=DAY: break
        time.sleep(float(E('STEP_SEC','60')))
    if th: th.join()
    publish(fin);say('終了','全レース終了' if fin else '交代')
    o=E('GITHUB_OUTPUT')
    if o: open(o,'a').write(f'next={"0" if fin else "1"}\nday={DAY}\n')
if __name__=='__main__': main()
