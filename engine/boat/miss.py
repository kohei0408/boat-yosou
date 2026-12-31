"""外れた理由の分類。レース後の結果だけを見て分類し、保存済みの予想は変えない。過去30日の外れ方と比べて多すぎる理由を仮説のきっかけにする"""
import glob
from .score import *
BF=os.path.join(ROOT,'data','miss_base.json');REP=os.path.join(ROOT,'reports','misses.md')
K=['本命が返還(F・欠場)','本命がスタートで出遅れ','本命の進入コースが変わった','本命がスタート以外で負けた','2・3着の順序だけ違い','3着だけ違い','2着から違い']
LATE=.05
def tech(path):
    O={}
    for s,S in json.load(open(path,encoding='utf-8'))['programs']['stadiums'].items():
        for rn,r in S['races'].items(): O[f"{r['date'].replace('-','')}_{int(s):02d}_{int(rn):02d}"]=(r.get('result') or {}).get('technique_number_source')
    return O
def why(P,top,z):
    """外れた予想1件の分類。戻り値: 理由, 詳細"""
    f=[int(v)-1 for v in z['tri'].split('|')[0].split('-')];p1=np.bincount(CA[:,0],P,6);h=int(p1.argmax());st=lambda b:z.get(f'rs{b+1}',np.nan);rank=int((P>P[CI[tuple(f)]]).sum())+1
    d=dict(本命=h+1,本命確率=float(p1[h]/p1.sum()),勝ち艇=f[0]+1,勝ち艇の見込み=float(p1[f[0]]/p1.sum()),結果の順位=rank,本命ST=st(h),勝ちST=st(f[0]),本命着=z.get(f'pl{h+1}',np.nan));ref={int(v)-1 for v in json.loads(z['refund']) if str(v).isdigit()}
    if h!=f[0]:
        c=z.get(f'co{h+1}',np.nan);gap=d['本命ST']-d['勝ちST']
        if h in ref: k=K[0]
        elif gap==gap and gap>=LATE: k=K[1]
        elif c==c and c!=h+1: k=K[2]
        else: k=K[3]
    else:
        t=[C[x] for x in top]
        k=K[4] if (f[0],f[2],f[1]) in t else K[5] if any(x[:2]==(f[0],f[1]) for x in t) else K[6]
    return k,d
def base():
    """過去30日（11/29〜12/28）の、予想したレースに対する理由ごとの割合"""
    from .improve import data,W,VA,pickle
    _,Q=data();q={r['rid']:r for r in Q[Q.day>=VA].to_dict('records')};E=pickle.load(open(os.path.join(W,'ev_11.pkl'),'rb'));n=0;c=dict.fromkeys(K,0);near=0
    for r,P in zip(E['r'],E['P']):
        if r[:8]<VA or r not in q: continue
        top=np.argsort(-P,kind='stable')[:5].tolist();s,h,_,_=grade(top,q[r])
        if s=='全点返還': continue
        n+=1
        if not h: k,d=why(P,top,q[r]);c[k]+=1;near+=d['結果の順位']<=10
    json.dump(dict(n=n,near=near/n,rate={k:v/n for k,v in c.items()}),open(BF,'w',encoding='utf-8'),ensure_ascii=False)
def table(D,Q,T):
    q={r['rid']:r for r in Q};O=[];n=0
    for d in D[D['種別']=='最終'].sort_values(['締切','rid']).to_dict('records'):
        z=q.get(d['rid'])
        if z is None: continue
        s,h,_,_=grade(d['top'],z)
        if s=='全点返還': continue
        n+=1
        if not h: k,x=why(d['P'],d['top'],z);O.append(dict(rid=d['rid'],締切=d['締切'][11:16],場=int(float(d['場'])),R=int(float(d['R'])),理由=k,決まり手=T.get(d['rid']) or '',買い目=d['買い目'],結果=z['tri'])|x)
    return n,O
def triggers(n,O):
    b=json.load(open(BF,encoding='utf-8'));out={}
    for k in K: m=sum(o['理由']==k for o in O);p=max(b['rate'][k],1e-4);out[k]=(m,n*p,float((m-n*p)/np.sqrt(n*p*(1-p))))
    m=sum(o['結果の順位']<=10 for o in O);p=b['near'];out['6〜10番目の組で決着']=(m,n*p,float((m-n*p)/np.sqrt(n*p*(1-p))));return out
def text(o):
    a=f"本命{o['本命']}号艇（1着見込み{o['本命確率']*100:.0f}%）"
    if o['理由'] in K[:4]:
        s='' if o['本命ST']!=o['本命ST'] else f"、ST {o['本命ST']:.2f} 対 勝った艇 {o['勝ちST']:.2f}"
        p=o['本命着'];a+=(f"が{p:.0f}着" if p==p and p<=6 else 'が着順なし')+s+f"。{o['勝ち艇']}号艇が{o['決まり手'] or '勝ち'}（見込み{o['勝ち艇の見込み']*100:.0f}%）"
    else: a+='は1着。'+o['理由']
    return a+f"。結果の組は予想の{o['結果の順位']}番目"
def write(D,Q,path):
    if not os.path.exists(BF): base()
    n,O=table(D,Q,tech(path));t=triggers(n,O);l=[f'# 外れた理由（{now()}）\n',f'採点済み{n}レース、外れ{len(O)}レース。理由は結果データ（着順、本番のスタート、進入、決まり手）からの分類で、原因を証明するものではない。\n','「スタートで出遅れ」は、本命のSTが勝った艇より0.05秒以上遅い場合。\n','| 理由 | 今日 | 過去30日の割合なら | z |','|---|---|---|---|']
    l+=[f'| {k} | {a} | {b:.1f} | {z:+.2f} |' for k,(a,b,z) in t.items()]+['\n「6〜10番目の組で決着」は他の理由と重なる。zが大きいほど、いつもより多い。\n','| 締切 | レース | 理由 | 内容 | 予想5点 | 結果 |','|---|---|---|---|---|---|']
    l+=[f"| {o['締切']} | 場{o['場']} {o['R']}R | {o['理由']} | {text(o)} | {o['買い目']} | {o['結果']} |" for o in O]
    open(REP,'w',encoding='utf-8').write('\n'.join(l)+'\n');return n,O,t
if __name__=='__main__':
    p=os.path.join(ROOT,'data','today_copy.json');_,Q,_=load(p);n,O,t=write(preds(),Q,p);print(open(REP,encoding='utf-8').read())
