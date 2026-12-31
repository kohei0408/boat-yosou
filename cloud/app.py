"""boat.share が作ったページを、iPhone向けの4タブの画面に組み替える。中身の数字と買い目は変えない。
使い方: python app.py 作業フォルダ 出力フォルダ YYYYMMDD"""
import sys,os,re,json,struct,zlib,shutil
HERE=os.path.dirname(os.path.abspath(__file__))
def icon(n):
    """6艇の色の帯を並べたアイコン（PNG）"""
    C=[(255,255,255),(22,25,27),(217,37,47),(28,98,201),(255,219,43),(21,127,70)];m=n*.17;w=(n-2*m)/6;R=[]
    for y in range(n):
        r=bytearray([0])
        for x in range(n):
            i=int((x-m)//w) if m<=x<n-m else -1;h=.50+.055*(5-i);on=0<=i<6 and n*(1-.17-h*.68)<=y<n*.83 and (x-m)%w>w*.12
            e=i==1 and ((x-m)%w<w*.2 or (x-m)%w>w*.93)
            r+=bytes((143,220,255) if on and e else C[i] if on else (0,0,0))
        R.append(bytes(r))
    k=lambda t,b:struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
    return b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+k(b'IDAT',zlib.compress(b''.join(R),9))+k(b'IEND',b'')
def cut(s,a,b): i=s.index(a);return s[i:s.index(b,i)]
def fold(h):
    """見出しのすぐ下の長い説明を「見方」にたたむ"""
    def f(m): return m[1]+'<details class=how><summary>見方</summary>'+m[2]+'</details>'
    return re.sub(r'(<h2 id=(?:s60|s45|done)>.*?</h2>)((?:<p class=(?:s|"s nl"|"s nl hl")>.*?</p>)+)',f,h,flags=re.S)
def build(h,day):
    h=re.sub(r'<meta name="claude:search"[^>]*>','',h)
    h=re.sub(r'人気は、当たった3連単が安いほうから.*?出ません。','',h)   # 公式オッズを使わないので人気は出ない
    h=h.replace('上の的中率','「成績」の的中率')
    css=cut(h,'<style>','</style>')[7:];js=h[h.index('</main>')+7:h.index('</body>')];vv=cut(h,'<section id=vv','</nav>')
    hd=cut(h,'<header>','<main>');big=re.search(r'<p class=big>(.*?)</p>',hd)[1];at=re.search(r'(\d\d:\d\d)時点の記録',hd)[1]
    v1=cut(h,'<h2 id=s60>','<h2 id=s45>');v2=cut(h,'<h2 id=s45>','<h2 id=done>');v3=cut(h,'<h2 id=done>','<h2>外れた理由');v4=h[h.index('<h2>外れた理由'):h.index('</main>')]
    n=lambda c:re.search(rf'<b class={c}>(\d+)</b>',h)[1];jd=f'{int(day[4:6])}月{int(day[6:])}日'
    V=[('now','これから',v1,f'<b class=c60>{n("c60")}</b>'),('hi','45%以上',v2,f'<b class=c45>{n("c45")}</b>'),('res','結果',v3,f'<b class=cd>{n("cd")}</b>'),('stat','成績',hd+v4,f'<b>{big}</b>')]
    tabs=''.join(f'<button type=button data-v={i} aria-pressed={"true" if i=="now" else "false"}>{b}<span>{x}</span></button>' for i,x,_,b in V)
    body=''.join(f'<div class=view id=v-{i}{"" if i=="now" else " hidden"}>{fold(c)}</div>' for i,_,c,_ in V)
    add,app=(open(os.path.join(HERE,f),encoding='utf-8').read() for f in('app.css','app.js'))
    return f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>競艇 3連単5点予想</title>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex"><meta name="theme-color" content="#000000"><meta name="format-detection" content="telephone=no">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="競艇予想"><link rel="apple-touch-icon" href="icon-180.png"><link rel="icon" type="image/png" href="icon-180.png"><link rel="manifest" href="app.webmanifest">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:ital,wght@0,600;0,700;1,700&amp;display=swap"><style>{css}
{add}</style></head><body data-day="{day}" data-at="{day[:4]}-{day[4:6]}-{day[6:]}T{at}:00+09:00">
<nav><div class=tp><h1>競艇予想 <small>{jd}</small></h1><p id=up role=status>{at} 更新</p></div>{vv}</nav><main>{body}</main>
<div id=tb role=group aria-label="画面の切り替え">{tabs}</div>{js}<script>{app}</script></body></html>"""
def main(work,site,day):
    s=lambda *a:os.path.join(site,*a);h=open(os.path.join(work,'share','index.html'),encoding='utf-8').read();o=build(h,day);os.makedirs(site,exist_ok=True)
    f=s('day.txt');old=open(f).read().strip() if os.path.exists(f) else day
    if old<day and os.path.exists(s('index.html')): shutil.copy2(s('index.html'),s(old+'.html'))   # 前の日の画面を残す
    P=sorted(x for x in os.listdir(site) if re.fullmatch(r'\d{8}\.html',x) and x[:8]<day)
    for x in P[:-3]: os.remove(s(x))
    o=re.sub(r'<br><a href="\d{8}\.html".*?</a>','',o)
    if P: x=P[-1];o=o.replace('</footer>',f'<br><a href="{x}">前回（{int(x[4:6])}月{int(x[6:8])}日）の結果を見る</a></footer>')
    open(s('index.html'),'w',encoding='utf-8').write(o);open(f,'w').write(day);open(s('.nojekyll'),'w').close()
    json.dump(dict(at=re.search(r'data-at="([^"]+)"',o)[1]),open(s('version.json'),'w'))
    for n in(180,512):
        if not os.path.exists(s(f'icon-{n}.png')): open(s(f'icon-{n}.png'),'wb').write(icon(n))
    json.dump(dict(name='競艇 3連単5点予想',short_name='競艇予想',start_url='./',display='standalone',background_color='#000000',theme_color='#000000',icons=[dict(src=f'icon-{n}.png',sizes=f'{n}x{n}',type='image/png') for n in(180,512)]),open(s('app.webmanifest'),'w',encoding='utf-8'),ensure_ascii=False)
    for x in('hero.jpg','hero-m.jpg'):
        if not os.path.exists(s(x)): shutil.copy2(os.path.join(work,'share',x),s(x))
if __name__=='__main__': main(*sys.argv[1:4])
