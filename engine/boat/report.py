"""live.html と final.md の集計・出力。予想は読むだけで書き換えない"""
import sys,html,shutil,subprocess,time
from .score import *
from .calib import adjust
OP=os.path.join(V,'predictions_odds.csv');IM=os.path.join(ROOT,'data','improve_state.json')
def fmt(s): return '対象なし' if not s['n'] else f"{s['hits']}/{s['n']}（{s['hit']:.1f}%、95%区間 {s['lo']:.1f}〜{s['hi']:.1f}%）"
def roi(s): return '-' if s['roi']!=s['roi'] else f"{s['roi']:.1f}%"
def odds_preds():
    if not os.path.exists(OP): return None
    D=pd.read_csv(OP,dtype=str);D['P']=[np.array([float(v) for v in s.split('|')]) for s in D['確率']];D['top']=[np.argsort(-p,kind='stable')[:5].tolist() for p in D.P];return D
def collect():
    I,Q,R=load(os.path.join(ROOT,'data','today_copy.json'));D=preds();S=scores(D,Q);t=now()
    if not len(S): S=pd.DataFrame(columns=['rid','種別','状態','的中','購入','払戻','固定的中','固定購入','固定払戻','厳選','本命的中','ll1','モデル版','直前情報','合計確率'])
    F=S[S['種別']=='最終'];K=S[S['種別']=='仮'];mi=missed(D,R,t)
    G={'最終予想（主要指標）':F,'仮予想（全件）':K,'仮予想（最終もあるレース）':K[K.rid.isin(F.rid)],'仮予想（予想漏れのレース）':K[K.rid.isin(mi.rid)],'厳選 39.5%以上（最終）':F[F['厳選'].astype(bool)]}
    have=set(q['rid'] for q in Q);A=dict(t=t,D=D,R=R,S=S,F=F,K=K,mi=mi,G=G,Q=Q,I=I,have=have)
    A['wait']=R[(R.closed<t)&(R.closed>START)&~R.rid.isin(have)];O=odds_preds();A['O']=O;A['odds']=[]
    if O is not None:
        q={r['rid']:r for r in Q};L=O.sort_values(['rid','回']).drop_duplicates(['rid','種別'],keep='last')
        for kind in('市場','混合'):
            rows=[]
            for d in L[L['種別']==kind].to_dict('records'):
                if d['rid'] in q and d['rid'] in set(F.rid): s,h,c,b=grade(d['top'],q[d['rid']]);rows.append(dict(rid=d['rid'],状態=s,的中=h,購入=c,払戻=b))
            x=pd.DataFrame(rows,columns=['rid','状態','的中','購入','払戻']);A['odds'].append((('基準B 市場オッズ' if kind=='市場' else 'オッズ混合'),x,F[F.rid.isin(x.rid)]))
    return A
def table(A):
    o=[(n,summary(s),summary(s,'固定')) for n,s in A['G'].items()];return o
def misses(A):
    from . import miss
    n,O,t=miss.write(A['D'],A['Q'],os.path.join(ROOT,'data','today_copy.json'));e=html.escape
    if not O: return ''
    a=''.join(f"<tr><td>{e(k)}<td class=n>{v[0]}<td class=n>{v[1]:.1f}<td class=n>{v[2]:+.1f}</tr>" for k,v in t.items());b=''.join(f"<tr><td>{o['締切']}<td>場{o['場']} {o['R']}R<td>{e(o['理由'])}<td>{e(miss.text(o))}<td>{e(o['結果'])}</tr>" for o in reversed(O))
    return f"<h2>外れた理由（{n}レース中、外れ{len(O)}）</h2><p class=s>着順、本番のスタート、進入、決まり手からの分類です。差は、過去30日の割合と比べてどれだけ多いかを表し、2を超えたら偶然とは考えにくい目安です。</p><div class=x><table><tr><th>理由<th class=n>今日<th class=n>過去の割合なら<th class=n>差</tr>{a}</table></div><details><summary>1レースごとに見る</summary><div class=x><table><tr><th>締切<th>レース<th>理由<th>内容<th>結果</tr>{b}</table></div></details>"
def bets(P,c):
    from .stake import plan
    return '　'.join(f"<span class=b>{html.escape(x)} <b>{y}円</b></span>" for x,y in zip(c,plan(P,c)))
def pickbox(A):
    from . import pick
    nx,G=pick.rows(A);s=pick.total(G);e=html.escape
    a=''.join(f"<tr><td>{d['締切'][11:16]}<td>場{int(float(d['場']))} {int(float(d['R']))}R<td>{d['種別']}<td class=n>{d['合計確率']*100:.1f}%<td>{bets(d['P'],d['七点'])}</tr>" for d in nx) or '<tr><td colspan=5>今はありません</tr>'
    b=''.join(f"<tr class='{'hit' if g['的中'] else ''}'><td>{g['締切'][11:16]}<td>場{int(float(g['場']))} {int(float(g['R']))}R<td>{'的中' if g['的中'] else '結果待ち' if g['状態']=='結果待ち' else '外れ'}<td class=n>{g['合計確率']*100:.1f}%<td>{e(g['結果'])}　{e(g['払戻金'])}{'円' if g['払戻金'] else ''}</tr>" for g in reversed(G))
    return f"<h2>合計確率45%以上のレース（参考）</h2><p>これから{len(nx)}レース。今日の成績は {fmt(s)}、仮想回収率 {roi(s)}（5点）。</p><p class=s>過去の回収率は、5点を本命に厚く買うと約86%、7点では約83%でした。主要指標の5点とは別に集計しています。</p><div class=x><table><tr><th>締切<th>レース<th>予想<th class=n>合計確率<th>買い目と金額（1レース1,000円）</tr>{a}</table></div>"+(f"<details><summary>終わった{len(G)}レース</summary><div class=x><table><tr><th>締切<th>レース<th>判定<th class=n>合計確率<th>結果と払戻</tr>{b}</table></div></details>" if G else '')
def live(A):
    def adj(d): v=adjust(d['合計確率'],d['モデル版']);return '-' if v is None else f'{v*100:.1f}%'
    z=A['F'][A['F']['状態']!='全点返還'];v=[adjust(p,m) for p,m in zip(z['合計確率'],z['モデル版'])];ok=[x is not None for x in v]
    cal=f"採点済みの最終予想{sum(ok)}レースの平均: 合計確率 {z['合計確率'][ok].mean()*100:.1f}%、補正後 {np.mean([x for x in v if x is not None])*100:.1f}%、実際の的中率 {z['的中'][ok].mean()*100:.1f}%。" if sum(ok) else ''
    e=lambda x:html.escape(str(x));q={r['rid']:r for r in A['Q']};s=summary(A['F']);b=summary(A['F'],'固定');sc={(r['rid'],r['種別']):r for r in A['S'].to_dict('records')}
    nx=A['R'][A['R'].closed>A['t']].sort_values('closed');nn=nx.iloc[0] if len(nx) else None;rows=[]
    P={(d['rid'],d['種別']):d for d in A['D'].to_dict('records')}
    for r in A['R'].sort_values(['closed','rid']).to_dict('records'):
        f,k=P.get((r['rid'],'最終')),P.get((r['rid'],'仮'));d=f or k;cl=r['closed']
        if not d and cl<=START: continue
        z=q.get(r['rid']);g=sc.get((r['rid'],'最終' if f else '仮'))
        kind='最終' if f else ('予想漏れ' if cl<=A['t'] else '仮')
        res='' if not z else f"{e(z['tri'].replace('|',' , '))}　{e(z['pay'].replace('|',' , '))}円"
        mark=('的中' if g['的中'] else '外れ') if g else ('結果待ち' if cl<=A['t'] else '')
        rows.append(f"<tr class='{'hit' if mark=='的中' else ''}'><td>{cl[11:16]}</td><td>場{r['st']} {r['rn']}R</td><td>{kind}{'・直前情報あり' if d and d['直前情報'] else ''}</td><td>{bets(d['P'],d['買い目'].split(' / ')) if d else '予想なし'}</td><td class=n>{d['合計確率']*100:.1f}%</td><td class=n>{adj(d)}</td><td>{res}</td><td>{mark}{'（返還あり）' if g and g['状態']=='返還あり' else ''}</td><td>{('的中' if g['固定的中'] else '外れ') if g else ''}</td></tr>" if d else f"<tr><td>{cl[11:16]}</td><td>場{r['st']} {r['rn']}R</td><td>予想漏れ</td><td colspan=6>予想なし</td></tr>")
    tb=''.join(f"<tr><td>{e(n)}</td><td>{e(fmt(x))}</td><td>{roi(x)}</td><td>{e(fmt(y))}</td></tr>" for n,x,y in table(A));
    for n,x,f in A['odds']: tb+=f"<tr><td>{n}（同じレースの最終予想: {e(fmt(summary(f)))}）</td><td>{e(fmt(summary(x)))}</td><td>{roi(summary(x))}</td><td>{e(fmt(summary(f,'固定')))}</td></tr>"
    H=json.load(open(IM,encoding='utf-8')) if os.path.exists(IM) else dict(hist=[],cycles=0,ver='v6',tried=[])
    im=''.join(f"<tr><td>{h['time'][5:16]}</td><td>{e(h['desc'])}</td><td class=n>{h['dll']:+.5f}</td><td class=n>{h['dhit']:+.2f}pt</td><td class=n>{h['boot']*100:.1f}%</td><td>{'採用' if h.get('adopted') else '不採用'}</td></tr>" for h in reversed(H['hist'])) or '<tr><td colspan=6>まだ実行していません</td></tr>'
    warn='<p class=w>的中率が目安の35〜38%を大きく上回っています。結果の混入を確認してください。</p>' if s['n']>=30 and s['lo']>38 else ''
    age=time.time()-os.path.getmtime(os.path.join(ROOT,'data','today_changed.txt')) if os.path.exists(os.path.join(ROOT,'data','today_changed.txt')) else 0
    if age>900 and nn is not None: warn+=f'<p class=w>元データが{age/60:.0f}分間更新されていません。</p>'
    try: pb=pickbox(A)
    except Exception as x: pb='';print('基準超え一覧エラー:',repr(x),flush=True)
    try: ms=misses(A)
    except Exception as x: ms='';print('外れ分析エラー:',repr(x),flush=True)
    h=f"""<!doctype html><html lang=ja><meta charset=utf-8><meta http-equiv=refresh content=60><meta name=viewport content="width=device-width"><title>競艇 3連単5点予想</title><style>
:root{{color-scheme:light dark}}body{{font:15px/1.6 "Yu Gothic UI",Meiryo,sans-serif;max-width:1180px;margin:0 auto;padding:20px 16px;background:light-dark(#fff,#16191d);color:light-dark(#1b2026,#e4e8ec)}}h1{{font-size:20px;margin:0}}h2{{font-size:16px;margin:28px 0 6px}}.big{{font-size:34px;font-weight:700;margin:12px 0 0}}.s{{color:light-dark(#59636e,#9aa5b1)}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:5px 10px 5px 0;border-bottom:1px solid light-dark(#dde2e7,#30363d);vertical-align:top}}th{{font-weight:600;position:sticky;top:0;background:light-dark(#fff,#16191d)}}.n{{text-align:right;font-variant-numeric:tabular-nums}}.hit{{background:light-dark(#dff3e4,#17351f)}}.w{{background:light-dark(#fff0d6,#40300f);padding:8px 12px}}.x{{overflow-x:auto}}.b{{white-space:nowrap}}</style>
<h1>競艇 3連単5点予想（{JD}）</h1><p class=s>集計 {A['t'][11:]}　60秒ごとに更新　次の締切: {f"{nn.closed[11:16]} 場{nn.st} {nn.rn}R" if nn is not None else "なし"}</p>{warn}
<p class=big>{f"{s['hit']:.1f}%" if s['n'] else '採点待ち'}</p><p>最終予想の的中 {fmt(s)}。固定5点は {fmt(b)}。<br>予想漏れ {len(A['mi'])}レース、結果待ち {len(A['wait'])}レース。</p>
{pb}<h2>成績の比較</h2><div class=x><table><tr><th>区分<th>的中<th>仮想回収率<th>同じレースの固定5点</tr>{tb}</table></div>
<h2>改善履歴（使用中: {e(H['ver'])}、試した候補 {len(H['tried'])}）</h2><div class=x><table><tr><th>時刻<th>変更内容<th class=n>対数損失の差<th class=n>的中率の差<th class=n>再現率<th>判定</tr>{im}</table></div>
{ms}<h2>予想と結果</h2><p class=s>{cal}補正後は、過去の当たり方に合わせた見込みです。買い目と厳選の判定には使いません。金額は1,000円を確率に比例して分けた参考で、上の回収率は1点100円の均等買いで計算しています。</p><div class=x><table><tr><th>締切<th>レース<th>予想<th>5点と金額（1レース1,000円）<th class=n>合計確率<th class=n>補正後<th>結果と払戻<th>判定<th>固定5点</tr>{''.join(rows)}</table></div></html>"""
    p=os.path.join(ROOT,'reports','live.html');open(p+'.tmp','w',encoding='utf-8').write(h);os.replace(p+'.tmp',p)
def sync():
    """live.pyが取得したtoday.jsonを写す。壊れていれば次回に回す。変化があれば履歴も残す"""
    s=os.path.join(V,'today.json');b=open(s,'rb').read();json.loads(b);p=os.path.join(ROOT,'data','today_copy.json');h=hashlib.sha256(b).hexdigest()
    if os.path.exists(p) and hashlib.sha256(open(p,'rb').read()).hexdigest()==h: return
    open(p+'.tmp','wb').write(b);os.replace(p+'.tmp',p);open(os.path.join(ROOT,'data','today_changed.txt'),'w').write(now())
    import gzip;os.makedirs(os.path.join(ROOT,'data','snap'),exist_ok=True);gzip.open(os.path.join(ROOT,'data','snap',now()[11:].replace(':','')+'_'+h[:8]+'.json.gz'),'wb').write(b)
import hashlib
def main():
    p=None;LG=open(os.path.join(ROOT,'data','improve.log'),'a',encoding='utf-8')
    while True:
        try:
            sync();A=collect();live(A);n=len(A['F'][A['F']['状態']!='全点返還']);st=json.load(open(IM,encoding='utf-8')) if os.path.exists(IM) else dict(scored=0)
            print(now(),f"採点{n} {fmt(summary(A['F']))} 漏れ{len(A['mi'])} 結果待ち{len(A['wait'])}",flush=True)
            if n-st['scored']>=20 and (p is None or p.poll() is not None) and time.time()-main.last>120:
                main.last=time.time();p=subprocess.Popen([sys.executable,'-m','boat.improve'],cwd=ROOT,stdout=LG,stderr=LG,creationflags=getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0));print(now(),'改善処理を開始',flush=True)
            if now()[11:16]>='23:30' or (not (A['R'].closed>now()).any() and not len(A['wait']) and (p is None or p.poll() is not None)): print('終了',flush=True);return
        except Exception as e: print(now(),'エラー、次の周期で再試行:',repr(e),flush=True)
        time.sleep(60)
main.last=0
if __name__=='__main__': main()
