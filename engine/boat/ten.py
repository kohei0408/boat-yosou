"""10点買い: 5点の合計確率が30%以上45%未満のレースで、3連単の上位10点を100円ずつ。保存済みの確率から選ぶ表示だけで、5点の予想・記録・主要成績は変えない。
範囲は過去約9万レース（2025・2026年）を見て2026-12-30に決めた。当日の結果に合わせて動かさない"""
from .score import *
from .calib import adjust
from .report import roi
LO,HI,K=.30,.45,10;SINCE=max(D1+' 00:00:00','2026-12-30 10:50:00')   # 画面に出し始めた時刻。これより前に締め切ったレースは数えない
def is_(d): return round((adjust(d['合計確率'],d['モデル版']) or d['合計確率'])*100)>=LO*100 and d['合計確率']<HI   # 下限は画面の％、上限は45%以上の一覧と同じ値で分ける
def top(P): return np.argsort(-np.asarray(P),kind='stable')[:K].tolist()
def name(c): return '-'.join(str(z+1) for z in C[c])
def page(d,z=None,past=False):
    win=set(z['tri'].split('|')) if z else set()
    t=top(d['P']);p=float(np.asarray(d['P'])[t].sum());five=set(top(d['P'])[:5])
    return f"<h4>3連単10点　<b class=ep>{p*100:.0f}%</b></h4><p>5点に、次に当たりやすい5点（点線）を足した買い方です。1点100円ずつ、合計1,000円です。</p><div class=k>"+''.join(f"<span{(' class=w' if c in five else " class='x w'") if name(c) in win else '' if c in five else ' class=x'}>{name(c)} <b>100円</b></span>" for c in t)+'</div>'+(done(d,z) if z else '')+('<p class=nt>このレースは、下の「10点買いの成績」には数えていません。</p>' if past and not ok(d) else '')+'<p class=nt>右の数字は、10点のどれかが当たる見込みです。過去の30〜45%のレースでは、的中率は5点で約39%、10点で約58%、回収率はどちらも約82%でした。10点では、当たりのうち約4割は戻りが1,000円未満です。</p>'
def ok(d): return d['種別']=='最終' and d['締切']>SINCE and is_(d)
def done(d,z):
    if not ok(d): return ''
    s,h,b,g=grade(top(d['P']),z)
    return f"<div class=hb><p>10点買い（100円ずつ）: {f'<b>的中 {g:,}円</b>' if h else '返還' if s=='全点返還' else '外れ'}</p></div>"
def total(D,Q):
    q={z['rid']:z for z in Q};G=[]
    for d in D.to_dict('records'):
        if ok(d) and d['rid'] in q:
            for n,k in(('5点',5),('10点',10)): s,h,b,g=grade(top(d['P'])[:k],q[d['rid']]);G.append(dict(n=n,状態=s,的中=h,購入=b,払戻=g))
    G=pd.DataFrame(G,columns=['n','状態','的中','購入','払戻']);return {n:summary(G[G.n==n]) for n in('5点','10点')}
def table(D,Q):
    T=total(D,Q);return f"<h3>10点買いの成績</h3><p class=s>5点の合計確率が30〜45%のレースだけを、{'' if SINCE[11:16]=='00:00' else SINCE[11:16].lstrip('0')+'より後の締切から'}数えています。上の的中率には入れていません。</p><table><tr><th>買い方<th>的中<th>回収率</tr>"+''.join(f"<tr><td>{n}<td>{f'{x['n']}レース中{x['hits']}' if x['n'] else '-'}<td>{roi(x) if x['n'] else '-'}</tr>" for n,x in T.items())+'</table>'
