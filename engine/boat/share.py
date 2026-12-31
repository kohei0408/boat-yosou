"""共有用ページ share/index.html を作る。予想は読むだけ。公式オッズの値は載せない（再配布しないため）"""
import re
from .report import *
N=dict(enumerate('桐生 戸田 江戸川 平和島 多摩川 浜名湖 蒲郡 常滑 津 三国 びわこ 住之江 尼崎 鳴門 丸亀 児島 宮島 徳山 下関 若松 芦屋 福岡 唐津 大村'.split(),1))
CSS=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'share.css'),encoding='utf-8').read()
# mv: 締切を過ぎた行を、ページの作り直しを待たずに「結果待ち」へ移す（表示だけ）
JS="""(function(){function mv(){var u=document.querySelector('#wait+ul');document.querySelectorAll('#l60 li[data-t]').forEach(function(x){if(Date.parse(x.dataset.t)>Date.now())return;var p=x.querySelector('.p'),q=x.querySelector('.q');if(!q){q=document.createElement('span');q.className='q';x.querySelector('.r').insertBefore(q,x.querySelector('.r small'))}if(p)q.innerHTML='見込み <b>'+parseFloat(p.textContent)+'%</b>';if(p){p.textContent='結果待ち';p.removeAttribute('style')}x.removeAttribute('data-t');x.hidden=false;[].forEach.call(u.children,function(y){if(!y.dataset.r)y.remove()});u.insertBefore(x,u.firstChild);document.querySelectorAll('.cd,#tab [data-g=wait] b').forEach(function(b){b.textContent=+b.textContent+1});var h=document.getElementById('wait');h.textContent=h.textContent.replace(/\\d+/,function(n){return +n+1})})}
function f(l,c,m){var n=0,w=Date.now();document.querySelectorAll('#'+l+' li[data-t]').forEach(function(x){var d=(Date.parse(x.dataset.t)-w)/60000,s=d>0&&d<=m;x.hidden=!s;n+=s});document.querySelectorAll('.'+c).forEach(function(x){x.textContent=n});return n}
function g(){mv();f('l45','c45',1e9);document.getElementById('e60').hidden=f('l60','c60',60)>0}g();setInterval(g,15000);var S={},SK='boat_open___DAY__';try{S=JSON.parse(sessionStorage.getItem(SK)||'{}')||{}}catch(e){}function sv(){try{sessionStorage.setItem(SK,JSON.stringify(S))}catch(e){}}
document.querySelectorAll('li[data-r]').forEach(function(x){var u=x.closest('ul'),k='o'+(u.id||'d')+x.dataset.r,b=x.querySelector('.ex');function o(v){x.classList.toggle('o',v);b.setAttribute('aria-expanded',String(v))}o(!!S[k]);x.addEventListener('click',function(){var v=!x.classList.contains('o');o(v);if(v)S[k]=1;else delete S[k];sv()})});
var T=document.querySelectorAll('#tab button');function tb(i){T.forEach(function(b){var v=b.dataset.g===i;b.setAttribute('aria-pressed',String(v));document.getElementById('g-'+b.dataset.g).hidden=!v})}T.forEach(function(b){b.addEventListener('click',function(){S.tab=b.dataset.g;sv();tb(S.tab)})});tb(document.getElementById('g-'+S.tab)?S.tab:'win');document.querySelectorAll('nav a').forEach(function(a){a.addEventListener('click',function(v){v.preventDefault();document.querySelector(a.getAttribute('href')).scrollIntoView({block:'start'})})})})()"""
# 買い目の数字を艇の色で塗る（文字の中身は変えない）
PAINT="""function paint(r){r.querySelectorAll('.k span').forEach(function(s){var t=s.firstChild,m=t&&t.nodeType===3&&t.data.match(/^\\s*([1-6])-([1-6])-([1-6])/);if(!m)return;t.data=t.data.slice(m[0].length);var f=document.createDocumentFragment();[1,2,3].forEach(function(j){if(j>1){var u=document.createElement('u');u.textContent='-';f.appendChild(u)}var i=document.createElement('i');i.className='n'+m[j];i.textContent=m[j];f.appendChild(i)});s.insertBefore(f,t)})}paint(document);document.querySelectorAll('#l60 .p,.q b').forEach(function(p){var v=parseFloat(p.textContent),k=Math.max(0,Math.min(1,(v-15)/40));if(v===v)p.style.color='hsl(200 80% '+Math.round(60+k*32)+'%)'})"""
VJS=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'vote.js'),encoding='utf-8').read()
SJS=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'slide.js'),encoding='utf-8').read()
JS,VJS,SJS=(x.replace('__DAY__',DAY) for x in(JS,VJS,SJS))
def main():
    from . import miss,ninki,pick,star,ten,trio,why
    sync();A=collect();t=A['t'];e=html.escape;q={r['rid']:r for r in A['Q']};s,b=summary(A['F']),summary(A['F'],'固定');k=summary(A['G']['厳選 39.5%以上（最終）']);P={(d['rid'],d['種別']):d for d in A['D'].to_dict('records')};sc={r['rid']:r for r in A['F'].to_dict('records')}
    from .stake import plan
    mi=set(A['mi'].rid);nx=[];dn=[];KD=[('win','当たったレース'),('win7','7点の追加分で当たったレース（5点の的中率には入れない）'),('lose','外れたレース'),('wait','結果待ち'),('leak','予想漏れ'),('back','全点返還（買い目がすべて返金。的中率に入れない）')];E={i:[] for i,_ in KD};n1=nst=nrf=0;lim=(pd.Timestamp(t)+pd.Timedelta(minutes=60)).strftime('%Y-%m-%d %H:%M:%S')
    px,pg=pick.rows(A);p7,p5=pick.total(pg,7),pick.total(pg,5);G7={g['rid']:g for g in pg};r45=[];RM=pick.removed(A['D'])
    gone=lambda r,win=None:(lambda x:f"<div class=g>{'変更前の予想には当たりの組が入っていました' if win is not None else '予想の変更で外した組'}：{e('、'.join(x))}</div>" if x else '')([c for c in RM.get(r,[]) if win is None or c in win])
    T3=trio.results();NK=ninki.table(A['Q'])
    def mark(h,d,win=()):   # 一押しの3連複を1点、★なら高オッズの買い目も足す
        a,b,c=d['rid'].split('_');z=q.get(d['rid']);i=h.rindex('</li>');h=h[:i]+trio.html(d['P'],T3.get((int(b),int(c))) if z else None,z['refund'] if z else '[]')+h[i:]
        if star.upset(d['P'])<star.LINE: return h
        b=''.join(f"<span class='x{' w' if x in win else ''}'>{x} <b>{d['P'][c]*100:.1f}%</b></span>" for c in star.picks(d['P']) for x in ['-'.join(str(z+1) for z in C[c])])
        h=h.replace('<small>',"<span class=sy role=img aria-label='荒れそう'> ★</span><small>",1).replace('<li','<li data-s=1',1);i=h.rindex('</li>')
        return h[:i]+f"<div class='hb k'><p>高オッズの買い目（30倍前後から。数字は当たる確率）</p>{b}</div>"+h[i:]
    yen=lambda z:'、'.join(f'{int(x):,}円' for x in z['pay'].split('|'))
    def vt(h,rid,closed,z=None):   # 投票の印。押した人のブラウザにだけ残る
        nm=f"{N[int(rid.split('_')[1])]} {int(rid.split('_')[2])}R";y='、'.join(f'{int(x):,}円' for x in z['pay'].split('|')) if z else ''
        i=h.index('<div class=r>');h=h[:i]+f"<label class=v><input type=checkbox aria-label='{nm}に投票した'></label><button type=button class=ex aria-expanded=false aria-label='{nm}の買い目'></button>"+h[i:]
        return h.replace('<li',f"<li data-r={rid} data-n='{nm}' data-c='{closed.replace(' ','T')}+09:00'"+(f" data-w='{e(z['tri'])}' data-y='{y}'" if z else ''),1)
    def now_(h,d):   # 締切前に出し直した予想（種別=最終）に色を付ける
        if d['種別']!='最終': return h
        return h.replace('<li','<li data-f=1',1).replace('<small>',f"<span class=q><em>直前予想</em>{'' if str(d['直前情報'])=='1' else '（直前情報なし）'}</span><small>",1)
    up=[f for r in A['R'].to_dict('records') if r['closed']>t for f in [P.get((r['rid'],'最終')) or P.get((r['rid'],'仮'))] if f];WY=why.get(up);RN=why.runs()
    WY|=why.get([f for r in A['R'].to_dict('records') if START<r['closed']<=t for f in [P.get((r['rid'],'最終')) or P.get((r['rid'],'仮'))] if f],True)
    def slide(h,d,past=False,z=None):   # これから・結果待ち・結果で同じものを出す。買い目の右に「流れと理由」を置く。横にスライドするか、上のボタンで切り替える
        i=h.index('<div class=k>');j=h.index('<div class=p>');k=h.index('</div>',j)+6;w=why.page(d,WY.get(d['rid']),RN,past);fi=d['種別']=='最終';tn=ten.is_(d)
        return h[:i]+h[j:k]+"<div class=sw><button type=button aria-pressed=true>5点買い</button>"+('<button type=button aria-pressed=false>10点買い</button>' if tn else '')+'<button type=button aria-pressed=false>流れと理由</button>'+('<button type=button aria-pressed=false>直前予想</button>' if fi else '')+"</div><div class=sl><div class=pg>"+h[i:j]+h[k:-5]+'</div>'+(f"<div class='pg wy ez'>{ten.page(d,z,past)}</div>" if tn else '')+f"<div class='pg wy'>{w}</div>"+(f"<div class='pg wy'>{why.pre_page(d,P.get((d['rid'],'仮')),WY.get(d['rid']),lambda x:adjust(x['合計確率'],x['モデル版']),set(z['tri'].split('|')) if z else ())}</div>" if fi else '')+"</div></li>"
    ST=[]   # 見込み％（画面に出した数字）と当たり外れ
    for r in A['R'].sort_values(['closed','rid']).to_dict('records'):
        if r['closed']<=START: continue
        f=P.get((r['rid'],'最終'));d=f or P.get((r['rid'],'仮'));z=q.get(r['rid']);g=sc.get(r['rid']);past=r['closed']<=t
        if not d: continue
        win=set(z['tri'].split('|')) if z else set();v=adjust(d['合計確率'],d['モデル版']);kind='予想漏れ（仮の予想）' if r['rid'] in mi else '最終予想' if f else '仮の予想'
        if past: right='結果待ち' if not z else ('予想漏れ' if not g else '返還' if g['状態']=='全点返還' else f'<span class=y>{yen(z)}</span> 的中' if g['的中'] else '外れ')+f"<small>{e(z['tri'].replace('|','、'))}{'' if g and g['的中'] else '<br>'+yen(z)}</small>"
        else: right=f"{v*100:.0f}%<small>{'自信度が高い' if d['合計確率']>=BAR else '当たる見込み'}</small>"
        h=f"<li{' class=hit' if past and g and g['的中'] else ''}><div class=r>{r['closed'][11:16]} {N[int(r['st'])]} {int(r['rn'])}R<small>{kind}</small></div><div class=k>{''.join(f'<span{chr(32)}class={chr(119) if x in win else chr(110)}>{e(x)}</span>' for x in d['買い目'].split(' / '))}</div><div class=p>{right}</div></li>"
        c=why.shown(d) if not past else d['買い目'].split(' / ')
        h=h[:h.index('<div class=k>')]+'<div class=k>'+''.join(f"<span{' class='+('w' if x in win else 'n') if past else ''}>{e(x)} <b>{y}円</b></span>" for x,y in zip(c,plan(d['P'],c)))+h[h.index('</div><div class=p>'):]
        h=h.replace('</li>',gone(r['rid'],win if past else None)+'</li>') if not past or z else h
        h=vt(mark(h,d,win),r['rid'],r['closed'],z if past else None)
        nk=f'<span class=nk>結果は約{NK[r["rid"]]}番人気</span>' if past and r['rid'] in NK else ''
        qv=lambda a,x:f'<span class=q>{a} <b>{x*100:.0f}%</b>{nk}</span><small>'   # 締切前に出していた見込み
        if past: h=h.replace('<small>',qv('見込み',v),1);h=h.replace('<li','<li data-f=1',1) if d['種別']=='最終' else h
        if past and f and g and g['状態']!='全点返還': ST.append((round(v*100),bool(g['的中'])))
        g7=G7.get(r['rid']) if past else None
        if g7:   # 45%以上は7点で見せていたので、結果でも7点を出し、7点としての当たり外れを書く
            ex=[x for x in g7['七点'] if x not in d['買い目'].split(' / ')];h=h.replace('</div><div class=p>',''.join(f"<span class='x{' w' if x in win else ''}'>{e(x)}</span>" for x in ex)+'</div><div class=p>',1);only=bool(g7['的中'] and g and not g['的中'])
            if only: h=h.replace(f'<br>{yen(z)}</small>','</small>',1).replace('<div class=p>外れ',f'<div class=p><span class=y>{yen(z)}</span> 外れ',1);h=h.replace('<li','<li class=hit',1).replace('</span> 外れ','</span> 7点で的中',1)
            r45.append((slide(h.replace(qv('見込み',v),qv('5点の合計確率',d['合計確率']),1),d,True,z),g7))
        sth=bool(past and z and f and g and g['状態']!='全点返還' and not g['的中'] and not (g7 and g7['的中']) and star.upset(d['P'])>=star.LINE and win&{'-'.join(str(v+1) for v in C[c]) for c in star.picks(d['P'])})
        ref=sth and r['closed']<=star.SINCE;sth=sth and not ref
        if ref: nrf+=1;E['win'].append(slide(h.replace(f'<br>{yen(z)}</small>','</small>',1).replace('<div class=p>外れ',f'<div class=p><span class=y>{yen(z)}</span> 参考',1),d,True,z))   # 「外れ」にも残し、件数と的中率には入れない
        if sth: nst+=1;h=h.replace(f'<br>{yen(z)}</small>','</small>',1).replace('<div class=p>外れ',f'<div class=p><span class=y>{yen(z)}</span> ★で的中',1).replace('<li','<li class=hit',1)   # ★を画面に出し始めた後のレースだけ
        if not past: h=slide(now_(h,d),d);far=r['closed']>lim;n1+=not far;h=h.replace('<li',f"<li data-t='{r['closed'].replace(' ','T')}+09:00'{' hidden' if far else ''}",1)
        else: h=slide(h,d,True,z);E['wait' if not z else 'leak' if not g else 'back' if g['状態']=='全点返還' else 'win' if g['的中'] else 'win7' if g7 and g7['的中'] else 'win' if sth else 'lose'].append(h)
        (dn if past else nx).append(h)
    n,O,T=miss.write(A['D'],A['Q'],os.path.join(ROOT,'data','today_copy.json'));ms=''.join(f'<tr><td>{e(a)}<td>{c}<td>{x:.1f}</tr>' for a,(c,x,_) in T.items() if a in miss.K and (c or x>=.5))
    from .stake import plan
    bet=lambda P,c:''.join(f'<span>{e(x)} <b>{y}円</b></span>' for x,y in zip(c,plan(P,c)))
    pl=''.join(now_(vt(mark(f"<li data-t='{d['締切'].replace(' ','T')}+09:00'><div class=r>{d['締切'][11:16]} {N[int(float(d['場']))]} {int(float(d['R']))}R<small>{'最終予想' if d['種別']=='最終' else '仮の予想'}</small></div><div class=k>{bet(d['P'],d['七点'])}</div><div class=p>{d['合計確率']*100:.0f}%<small>5点の合計確率</small></div>{gone(d['rid']) if d['種別']=='最終' else ''}</li>",d),d['rid'],d['締切']),d) for d in px) or '<li>今はありません</li>'
    ss=star.total(A);stx=f"今日の★は{ss['all']}レース中{ss['up']}レースが30倍以上、5点の的中は{ss['hits']}です。" if ss['all'] else ''
    def band(nm,lo,hi):   # 見込みの帯ごとに、当たりと外れの割合を1本の棒にする
        x=[(p,h) for p,h in ST if lo<=p<hi];n=len(x);w1=sum(h for _,h in x);m=n-w1
        if not n: return f"<div class=sb><p><b>{nm}</b><span>まだありません</span></p></div>"
        ev=sum(p for p,_ in x)/n;r=w1/n*100
        return f"<div class=sb><p><b>{nm}</b><span>{n}レース中 <strong>{w1}的中</strong>・{m}外れ</span></p><div class=st role=img aria-label='見込み{nm}は{n}レース中{w1}的中、{m}外れ。的中率{r:.0f}%、見込みの平均{ev:.0f}%'>"+(f"<i class=a style='flex:{w1}'>{r:.0f}%</i>" if w1 else '')+(f"<i class=z style='flex:{m}'>{100-round(r)}%</i>" if m else '')+f"<u style='left:{ev:.1f}%'></u></div></div>"
    if (len(ST),sum(h for _,h in ST))!=(s['n'],s['hits']): print('スタッツの件数が上の的中率と合いません',len(ST),s['n'])
    stat=''.join(band(*b) for b in [('50%以上',50,101),('40〜49%',40,50),('30〜39%',30,40),('20〜29%',20,30),('20%未満',0,20)])
    pct=lambda x:f"{x['hit']:.1f}%" if x['n'] else '-';w=lambda x:min(100,x['hit']/60*100) if x['n'] else 0
    G3=[('win','当たり',['win']),('lose','外れ',['lose']),('wait','結果待ち',['wait']),('etc','その他',['leak','back'])];nmk=dict(KD)
    tabs=''.join(f"<button type=button data-g={i} aria-pressed=false>{x} <b>{sum(len(E[y]) for y in v)}</b></button>" for i,x,v in G3)+f"<button type=button data-g=r45 aria-pressed=false>45%以上 <b>{len(r45)}</b></button>"
    grp=''.join(f'<div id=g-{g}>'+''.join(f'<h3 id={i}>{nmk[i]}（{len(E[i])}）</h3>'+(f'<p class=s>3連単5点の的中は{len(E[i])-nst-nrf}レースです。ほかに、★の高オッズの買い目で当たった{nst}レース（「★で的中」）も入れています。★は、上の的中率には入れていません。</p>' if i=='win' else '')+'<ul>'+(''.join(reversed(E[i])) or '<li>まだありません</li>')+'</ul>' for i in v)+'</div>' for g,_,v in G3)
    o=sorted(x[:8] for x in os.listdir(os.path.join(ROOT,'share')) if re.fullmatch(r'\d{8}\.html',x) and x[:8]<DAY);prev=f'<br><a href="{o[-1]}.html" style="color:inherit">前回（{int(o[-1][4:6])}月{int(o[-1][6:])}日）の結果を見る</a>' if o else ''
    doc=f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>競艇 3連単5点予想</title><meta name="claude:search" content="{JD}の競艇の3連単予想と結果の一覧。各レースの5点の買い目、当たる見込み、的中と外れ、固定5点との比較、外れた理由を載せた成績ページ。黒と水色の画面で、夜の水面を走る艇の写真に的中率を大きく重ねている。"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:ital,wght@0,600;0,700;1,700&amp;display=swap"><style>{CSS}</style></head><body>
<nav aria-label="ページ内の移動"><div><a href=#s60>これから <b class=c60>{n1}</b></a><a href=#s45>45%以上 <b class=c45>{len(px)}</b></a><a href=#done>結果 <b class=cd>{len(dn)}</b></a></div><section id=vv aria-label="投票したレース"><span id=vn></span><div id=vc></div><div id=vp hidden></div></section></nav>
<header><picture><source media="(max-width:600px)" srcset="hero-m.jpg"><img src="hero.jpg" alt="ナイターの水面で、ターンマークを回る1号艇と後続の艇"></picture><div><h1>競艇 3連単5点予想　{JD}</h1><p class=big>{pct(s)}</p><p>{f"{s['n']}レース中{s['hits']}的中（95%の誤差の範囲は{s['lo']:.0f}〜{s['hi']:.0f}%）。" if s['n'] else 'まだ採点したレースはありません。'}{t[11:16]}時点の記録です。</p><div class=bars><div>この予想<i style="width:{w(s):.0f}%"></i><b>{pct(s)}</b></div><div>固定の5点<i style="width:{w(b):.0f}%"></i><b>{pct(b)}</b></div></div></div></header><main>
<h2 id=s60>これからのレース（1時間以内、<span class=c60>{n1}</span>）</h2><p class=s>行を押すと買い目と金額が開きます。見込みが30〜45%のレースには「10点買い」のタブも出ます。5点より当たりやすい分、1回の戻りは小さくなります。「流れと理由」ではその組にした理由、「直前予想」では仮の予想から何を変えたかが見られます。右の数字は、5点のどれかが当たる見込みです。仮の予想は、締切の約6分前までに最終予想へ置き換わり、その後も締切前に変わることがあります。変わって外れた組も、行を開くと出ます。一押しの3連複は、3艇の組のうち当たる確率が一番高い1点です。金額の1,000円には入れていません。</p><p class="s nl"><i></i><span>青いレースは<b>直前予想</b>です。展示タイムや風などの直前情報と、選手の今日の前走を入れて、出し直した予想です。色のないレースは仮の予想で、まだ変わります。</span></p><p class=s><b class=sy>★</b> は荒れそうなレースです。行を押すと、高オッズの買い目も出ます。過去60日では、★のレースの約63%が30倍以上で決着しました（★なしは約39%）。ただし、この5点が当たるのは約11%、回収率は約75〜80%です。{stx}金額は、1レース1,000円を100円単位で分けた参考です。当たる確率が高い組ほど多く、合計45%以上のレースでは本命にさらに厚くしています。</p><ul id=l60>{''.join(nx)}</ul><p class=s id=e60{'' if n1==0 else ' hidden'}>1時間以内に締め切るレースはありません。</p>
<h2 id=s45>合計確率45%以上のレース（<span class=c45>{len(px)}</span>）</h2><p class=s>自信度の高いレースを、5点で買う場合の参考です。1,000円を、本命に厚く分けています。過去のデータでは、この買い方の回収率は約86%で、100%を下回ります。今日の成績は{f"{p5['n']}レース中{p5['hits']}的中、回収率{roi(p5)}です" if p5['n'] else 'まだありません'}。</p><ul id=l45>{pl}</ul>
<h2 id=done>終わったレース（<span class=cd>{len(dn)}</span>）</h2><p class=s>新しい順です。見込みは、締切前に出していた「5点のどれかが当たる確率」です。色の付いた組が当たりです。行を開くと、締切前と同じ内容（買い目と金額、10点買い、流れと理由、直前予想、一押しの3連複）が見られます。払戻金は100円あたりです。3連複の当たりは、件数や的中率に入れていません。人気は、当たった3連単が安いほうから何番目だったかです。締切の数分前のオッズから数えた目安で、オッズを取れなかったレースには出ません。上の的中率は、全レースを5点でそろえて数えています。最終予想が間に合わなかったレースは「予想漏れ」とし、的中率に入れていません。{f'今日の予想漏れは{len(mi)}レースです（記録を始める前に締め切ったレースを含みます。予想がないレースは一覧に出ません）。' if mi else ''}</p><p class="s nl"><i></i><span>青いレースは<b>直前予想</b>で採点しています。</span></p><p class="s nl hl"><i></i><span>明るい青は、当たったレースです。</span></p>
<div id=tab role=group aria-label=結果の種類>{tabs}</div>{grp}<div id=g-r45><h3 id=r45>45%以上のレースの結果（{len(r45)}）</h3><p class=s>5点で数えています。</p><ul>{''.join(x for x,_ in reversed(r45)) or '<li>まだありません</li>'}</ul></div>
<h2>外れた理由</h2><p class=s>採点した{n}レースのうち、外れた{len(O)}レースを着順とスタートから分類しました。</p><table><tr><th>理由<th>今日<th>過去30日の割合なら</tr>{ms}</table>
<h2 id=stats>今日のスタッツ</h2><p class=s>見込み％ごとに、どれくらい当たって、どれくらい外れたかです。採点した{s['n']}レースを5点で数えています。</p><p class=lg><span><i class=a></i>当たり</span><span><i class=z></i>外れ</span><span><u></u>見込みの平均</span></p>{stat}<p class=s>水色が白い線に届いていれば、見込みどおりに当たっています。件数が少ない帯は、割合が大きくぶれます。</p>{ten.table(A['D'],A['Q'])}
<footer>過去のデータから学習したモデルによる、検証用の予想です。舟券は買っていません。過去の検証では回収率が100%を下回っており、購入を勧めるものではありません。予想はすべて締切前に保存し、後から直していません。固定の5点は、1-2-3、1-2-4、1-3-2、1-3-4、1-4-2です。元データは非公式の Boatrace Open API です。{prev}</footer></main><script>{PAINT}</script><script>{JS}</script><script>{VJS}</script><script>{SJS}</script></body></html>"""
    d=os.path.join(ROOT,'share');os.makedirs(d,exist_ok=True);open(os.path.join(d,'index.html'),'w',encoding='utf-8').write(doc);print(t,fmt(s),'今後',len(nx),'終了',len(dn),len(doc))
if __name__=='__main__': main()
