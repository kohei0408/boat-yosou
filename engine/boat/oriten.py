"""BOATCAST のオリジナル展示（一周・まわり足・直線）。読み取り・保存・直前予想への反映。
取得は 1レース最大2回、同時接続1、間隔6秒以上。403・429 などが出たら今日の取得を止める。数値は公開ページに載せない"""
import os,sys,re,json,time,datetime,urllib.request,urllib.error
from .flow_model import *
D=os.path.join(ROOT,'data','oriten_live');SD=os.path.join(ROOT,'models','ori_sd.json');URL='https://race.boatcast.jp/txt/{j:02d}/bc_oriten_{d}_{j:02d}_{r:02d}.txt';UA='boat-loop/0.1';GAP_S=6
def parse_txt(s):
    """{艇番: [一周（半周ラップ）, まわり足, 直線]}。読めない値は None"""
    L=s.replace('\r','').split('\n')
    if not L or not L[0].startswith('data=') or len(L)<9: return {}
    H=[re.sub(r'\s','',x) for x in L[2].split('\t')];o={}
    for l in L[3:]:
        c=l.split('\t')
        if len(c)<3 or c[0] not in tuple('123456'): continue
        z={}
        for k,q in zip(H,c[2:]):
            try: z[k]=float(q)
            except ValueError: pass
        o[c[0]]=[z.get('一周',z.get('半周ラップ')),z.get('まわり足'),z.get('直線')]
    return o
def zval(o,jcd,sd):
    """レース内の平均との差を、場ごとのばらつきで割る。外れ値は捨て、5艇以上そろわない項目は使わない"""
    a=np.full((6,3),np.nan)
    for k,v in o.items(): a[int(k)-1]=[np.nan if x is None else x for x in v]
    Z=np.full((6,3),np.nan)
    for c in range(3):
        g=sd.get(str(int(jcd)),[None]*3)[c]
        if not g: continue
        x=np.where(np.abs(a[:,c]-g[0])>g[0]*.12,np.nan,a[:,c])
        if np.isfinite(x).sum()>=5: Z[:,c]=np.clip((x-np.nanmean(x))/g[1],-3,3)
    return Z
def mix(P,Z,w):
    """Z: (n,6,3)。速い（小さい）ほど上げる。w: 1着用3つ, 2・3着用3つ"""
    F=-np.nan_to_num(np.asarray(Z,float));a=F@np.array(w[:3]);b=F@np.array(w[3:]);L=np.log(np.maximum(P,1e-9))+a[:,CA[:,0]]+b[:,CA[:,1]]+b[:,CA[:,2]];return norm(np.exp(L-L.max(1,keepdims=True)))
def load(rid):
    f=os.path.join(D,rid+'.json');return json.load(open(f,encoding='utf-8'))['v'] if os.path.exists(f) else {}
class Halt(Exception): pass
LOG=os.path.join(ROOT,'data','oriten_requests.csv');STOP=os.path.join(ROOT,'data','oriten_STOPPED_{}.txt');_n=lambda:datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S');_last=[0.]
def get(rid):
    d,j,r=rid.split('_');u=URL.format(d=d,j=int(j),r=int(r))
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=8) as h: s=h.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e: raise Halt(f'HTTP {e.code}') if e.code in(401,403,429) else e
    if re.search(r'captcha|access denied|アクセスが拒否|アクセスを制限|アクセスが集中',s,re.I): raise Halt('アクセス拒否の表示')
    return s
def pull(todo,fetch=get,limit=40):
    """todo: [(rid, 締切)]。展示が出たレースだけを、締切の60秒前までに順番に取る。1レース最大2回（失敗も1回と数える）"""
    stop=STOP.format(_n()[:10].replace('-',''));t0=time.time();os.makedirs(D,exist_ok=True)
    cnt={}
    if os.path.exists(LOG):
        for l in open(LOG,encoding='utf-8'): k=l.split(',')[0];cnt[k]=cnt.get(k,0)+1
    for rid,cl in sorted(todo,key=lambda x:x[1]):
        if os.path.exists(stop) or time.time()-t0>limit: return
        if rid[9:11]=='03' or cnt.get(rid,0)>=2 or len(load(rid))==6: continue      # 江戸川は公開なし
        time.sleep(max(0,GAP_S-(time.time()-_last[0])))
        if (datetime.datetime.strptime(cl,'%Y-%m-%d %H:%M:%S')-datetime.datetime.now()).total_seconds()<60: continue
        _last[0]=time.time();res=''
        try:
            v=parse_txt(fetch(rid));res=f'{len(v)}艇'
            if v: f=os.path.join(D,rid+'.json');json.dump(dict(t=_n(),v=v),open(f+'.tmp','w',encoding='utf-8'));os.replace(f+'.tmp',f)
        except Halt as e: res=str(e);open(stop,'w',encoding='utf-8').write(f'{_n()} {rid} {e}');print('足のタイムの取得を本日停止:',rid,e,flush=True)
        except Exception as e: res=type(e).__name__
        open(LOG,'a',encoding='utf-8',newline='\n').write(f'{rid},{_n()},{res}\n')
class OM(FM):
    """当日の流れ入りの直前予想に、足のタイムを足す。取得するのは予想ループ(live.py)の中だけ"""
    def __init__(s,base,w,sd): s.__dict__.update(base.__dict__);s.ow=[float(v) for v in w];s.sd=sd
    def predict(s,R):
        try:
            if os.path.basename(sys.argv[0])=='live.py': pull(list(zip(R.rid.values[::6],R.closed.values[::6])))
        except Exception as e: print('足のタイムを取得できないため続行:',repr(e),flush=True)
        P=FM.predict(s,R)
        try:
            Z=np.stack([zval(load(r),r[9:11],s.sd) for r in R.rid.values[::6]]);h=np.isfinite(Z[:,:,0]).sum(1)>=5
            if not h.any(): return P
            N=P.copy();N[h]=mix(P[h],Z[h],s.ow);assert N.shape==P.shape and np.isfinite(N).all() and np.allclose(N.sum(1),1,atol=1e-6);return N
        except Exception as e: print('足のタイムを反映できないため、元の予想で続行:',repr(e),flush=True);return P
