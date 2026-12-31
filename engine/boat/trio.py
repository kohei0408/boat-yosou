"""一押しの3連複（各レース1点）。保存済みの120通りの確率を3艇の組ごとに足し、一番高い組を出す。表示だけで、5点の成績には入れない"""
import json
from .score import *
SINCE=D1+' 00:00:00'   # 画面に出し始めた時刻。これより前の締切の分は、保存済みの予想から後で計算したもの
TR=sorted({tuple(sorted(c)) for c in map(tuple,CA.tolist())});TI={t:i for i,t in enumerate(TR)};MP=np.array([TI[tuple(sorted(c))] for c in CA.tolist()])
def best(P):
    """(3艇の組 0-5, 当たる確率)"""
    q=np.bincount(MP,np.asarray(P,float),20);i=int(np.argmax(q));return TR[i],float(q[i]/q.sum())
def results(path=None):
    """{rid: {3艇の組: 払戻}}"""
    d=json.load(open(path or os.path.join(ROOT,'data','today_copy.json'),encoding='utf-8'));O={}
    for s,S in d['programs']['stadiums'].items():
        for r,x in S['races'].items():
            t=((x.get('result') or {}).get('payouts') or {}).get('trio') or [];w={tuple(sorted(int(v)-1 for v in y['combination'].split('='))):int(y['amount']) for y in t if y.get('amount') and '=' in str(y.get('combination'))}
            if w: O[(int(s),int(r))]=w
    return O
def grade3(c,w,refund):
    """返還の艇が入った組は返還。同着は払戻のある組のどれでも的中"""
    if set(c)&{int(v)-1 for v in json.loads(refund) if str(v).isdigit()}: return '返還',0
    return ('的中',w[c]) if c in w else ('外れ',0)
def html(P,w=None,refund='[]'):
    c,p=best(P);s,y=grade3(c,w,refund) if w else ('',0);t='<u>=</u>'.join(f'<i class=n{i+1}>{i+1}</i>' for i in c)
    e={'的中':f'的中 {y:,}円','外れ':'外れ','返還':'返還'}.get(s,'')
    return f"<div class='hb k t3'><p>一押しの3連複（当たる見込み {p*100:.0f}%、順番は問いません）</p><span class={'w' if s=='的中' else 'n'}>{t}{f' <b>{e}</b>' if e else ''}</span></div>"
