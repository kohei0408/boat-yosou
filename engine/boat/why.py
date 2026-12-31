"""これからのレースの「流れ」と「選んだ理由」。予想は変えない（読むだけ）。
流れは保存済みの120通りの確率から、理由は現行モデルの寄与（LightGBMのpred_contrib）から作る。
同じ入力で計算し直した確率が保存済みの予想と一致したレースだけに理由を出す。"""
import os,json,pickle
from .cand import *
from .cand import attach
from prep import parse
from . import flow_model as fm
from . import oriten as ot
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));V=os.path.join(ROOT,'verified');CF=os.path.join(ROOT,'data','why.json')
G={}
for g,s in dict(lane='lane st course SL_w SL_t2 SL_t3 prev gap',power='rank rank_d rank_r rank_in nwr nwr_d nwr_r nwr_in n2 n2_d n2_r n3 lwr lwr_d lwr_r l2 l3',own='RL_w RL_t2 RL_t3 RL_w_d RL_w_r RL_t3_d RL_t3_r',
    form='E_res4 E_res15 E_res4_d E_res4_r E_res15_d E_res15_r E_res15_in',start='ast ast_d ast_r ast_in E_rs15 E_rs15_d E_rs15_r E_rs15_in',est='est est_d est_r est_in',ext='ext ext_d ext_r ext_in X_Rext60',motor='m2 m3 m2_d m2_r').items(): G|={c:g for c in s.split()}
L1=dict(L1rank='power',L1nwr='power',L1ast='start',L1est='est',L1ext='ext',L1RL_w='own',L1E_res15='form')
def grp(c,lane): return G.get(c) or ('motor' if c.startswith('X_M') else (L1[c] if lane==0 else 'l1') if c in L1 else None)
_m={}
def load():
    if not _m:
        d=json.load(open(os.path.join(ROOT,'models','active.json'),encoding='utf-8'));_m['ver']=d['ver']
        for i,k in((0,'file'),(1,'file1')): _m[i]=pickle.load(open(os.path.join(ROOT,'models',d[k]),'rb'))
        _m['v6']=pickle.load(open(os.path.join(V,'models_today.pkl'),'rb'))   # モーター追加前に出した予想用
        _m['I0']=pd.read_pickle(os.path.join(V,'inputs.pkl'));_m['Q0']=__import__('prep').results(V)
    return _m
def contrib(ms,A): return np.mean([m.predict(A,pred_contrib=True)[:,:-1] for m in ms],0)
def rk(v,up):
    """6艇中の順位（1が一番良い）"""
    v=np.asarray(v,float);return lambda i:None if np.isnan(v[i]) else 1+int(((v>v[i]) if up else (v<v[i])).sum())
def fact(g,r,i,stage,good):
    """寄与の向きと実際の数字の向きが合う時だけ、数字つきの文にする"""
    ok=lambda k:k is not None and (k<=3 if good else k>=4)
    def one(c,up,txt):
        k=rk(r[c].values,up)(i);return txt(r[c].values[i])+f'（6艇中{k}位）' if ok(k) else None
    if g=='lane':
        w=r['SL_w' if stage==0 else 'SL_t2'].values[i]*100
        if stage==0: return f'この場の{i+1}枠は1着率が約{w:.0f}%' if (w>=30)==good else None
        return f'この場の{i+1}枠は2着以内が約{w:.0f}%' if good and w>=33 else None
    if g=='power': return one('nwr',1,lambda v:f'全国勝率{v:.2f}')
    if g=='own': return one('RL_w' if stage==0 else 'RL_t3',1,lambda v:f"{i+1}枠での{'1着率' if stage==0 else '3着以内率'}が約{v*100:.0f}%")
    if g=='form': return one('E_res15',0,lambda v:'最近の着順の'+('良さ' if good else '悪さが目立つ'))
    if g=='start': return one('ast',0,lambda v:f'平均スタート{v:.2f}秒')
    if g=='est': return one('est',0,lambda v:f"展示のスタート{f'{v:.2f}秒' if v>=0 else f'がフライング{-v:.2f}秒'}")
    if g=='ext': return one('ext',0,lambda v:f'展示タイム{v:.2f}秒')
    if g=='motor': return one('m2',1,lambda v:f'モーター2連対率{v:.0f}%') or (one('X_Mres30',0,lambda v:'モーターの直近30日の成績') if 'X_Mres30' in r else None)
    if g=='l1' and good:
        k=rk(r.nwr.values,1)(0);return f'1号艇の全国勝率が6艇中{k}位と低め' if k and k>=4 else None
def top(names,v,lane,r,stage,good,n):
    s={}
    for c,x in zip(names,v):
        g=grp(c,lane)
        if g: s[g]=s.get(g,0)+float(x)
    out=[]
    for g,x in sorted(s.items(),key=lambda t:-t[1] if good else t[1]):
        if (x<=.02 if good else x>=-.02): break
        t=fact(g,r,lane,stage,good)
        if t: out.append(t)
        if len(out)==n: break
    return out
in3=lambda p:np.array([p[(CA==i).any(1)].sum() for i in range(6)])
PG=dict(ext=('ext','ext_d','ext_r','ext_in'),est=('est','est_d','est_r','est_in'),course=('course',))
gen=lambda d:0 if 'motor' not in str(d['モデル版']) else 1 if 'flow' not in str(d['モデル版']) or not int(d['直前情報']) else 3 if 'foot' in str(d['モデル版']) else 2
def runs(I=None,Q=None):
    """今日の前走。{(rid,艇0-5): [着順の良さ, 着順, レース番号, 枠]}"""
    try:
        if I is None: I,Q=map(pd.DataFrame,parse(os.path.join(ROOT,'data','today_copy.json')))
        if not len(Q): return {}
        z=fm.prev(I,Q);z=z[z.pres.notna()];return {(a,int(b)-1):[float(c),int(d),int(e[-2:]),int(g)] for a,b,c,d,e,g in zip(z.rid,z.lane,z.pres,z.ppl,z.prid,z.plane)}
    except Exception as e: print('前走の表示を飛ばしました',repr(e),flush=True);return {}
rt=lambda v:f"{v[2]}Rに{v[3]}枠で"+(f'{v[1]}着' if v[1]<=6 else '着外')
def before(m,x,C1,N2,p0,p,f,r,run=None,foot=None):
    """直前情報だけの効果。3着以内の確率が大きく動いた艇と、その向きに合う直前情報を返す"""
    a,c=in3(p0),in3(p);out=[]
    for i in np.argsort(-np.abs(c-a)):
        i=int(i);up=bool(c[i]>a[i])
        if abs(c[i]-a[i])<.02 or len(out)==4: break
        v=dict(zip(m.F,C1[i])) 
        if i!=f:
            for k,u in zip(N2,contrib(m.m[0],m.ft(x[None],[np.array([f])],np.array([i])))[0]): v[k]=v.get(k,0)+u
        g={k:sum(v.get(y,0) for y in ys) for k,ys in PG.items()};t=[]
        for k,u in sorted(g.items(),key=lambda w:-abs(w[1])):
            if (u>0)!=up or abs(u)<.02: continue
            if k=='course':
                if r.course.values[i]==r.course.values[i] and int(r.course.values[i])!=i+1: t.append(f'展示で{int(r.course.values[i])}コースに入った')
            else:
                w=fact(k,r,i,0,up)
                if w: t.append(w)
        if run and run[i] and (run[i][0]<-.5 if up else run[i][0]>.5): t=[f"今日の前走が{'良かった' if up else '悪かった'}（{rt(run[i])}）"]+t
        if foot is not None:
            q=[n for n,z in zip(('一周のタイム','まわり足','直線の伸び'),foot[i]) if np.isfinite(z) and (z<-.5 if up else z>.5)]
            if q: t=[f"展示の{'と'.join(q)}が{'良かった' if up else '悪かった'}"]+t
        out.append([i,up,t[:3],round(float(a[i])*100),round(float(c[i])*100)])
    return out
def build(rows):
    """rows: 表示中の予想。戻り値 {rid: 理由}"""
    M=load();I,_=parse(os.path.join(ROOT,'data','today_copy.json'));I=pd.DataFrame(I);R=features(pd.concat([M['I0'],I]),M['Q0']);out={}
    I,Q=pd.DataFrame(I),pd.DataFrame(_);run=runs(I,Q)
    for pv,mo in((0,1),(1,1),(1,2),(1,3),(0,0),(1,0)):
        m=M[pv] if mo else M['v6'][pv];w={d['rid']:d for d in rows if int(d['直前情報'])==pv and gen(d)==mo}
        a=R[R.rid.isin(w)];
        if not len(a): continue
        if mo: a=extra(attach(a,m.tab),m.xn)
        P0=M[0].predict(a.drop(columns=[c for c in a if c.startswith('X_')])) if pv and mo else None   # 同じモデル世代で直前情報だけを抜いた確率
        nx=a.drop(columns=[c for c in a if c.startswith('X_')]);P=m.predict(nx) if mo==3 or not mo else fm.FM.predict(m,nx) if mo==2 else CM.predict(m,nx);X=m.x(a);K=[c for c in('nwr','ast','est','ext','rank','E_res15','RL_t3') if c in m.F]
        N2=list(m.F)+['prev']+K+['gap'];C1=contrib(m.m1,X.reshape(-1,len(m.F))).reshape(-1,6,len(m.F))
        for q,rid in enumerate(a.rid.values[::6]):
            d=w[rid]
            if not np.allclose(P[q],np.asarray(d['P'],float),atol=3e-5): continue
            r=a.iloc[q*6:q*6+6];p=P[q];p1=np.bincount(CA[:,0],p,6);f=int(p1.argmax());z=dict(t=d['予想時刻'],why=top(m.F,C1[q,f],f,r,0,True,3),bad=top(m.F,C1[q,f],f,r,0,False,1),sec=[]);g2=int(np.argsort(-p1)[1]);z['riv']=[g2,top(m.F,C1[q,g2],g2,r,0,True,2)] if p1[g2]>=.25 else None
            p2=np.bincount(CA[CA[:,0]==f,1],p[CA[:,0]==f],6)
            for c in np.argsort(-p2)[:2]:
                A=m.ft(X[q:q+1],[np.array([f])],np.array([c]));assert A.shape[1]==len(N2);z['sec'].append([int(c),top(N2,contrib(m.m[0],A)[0],int(c),r,1,True,2)])
            if pv:
                co=r.course.values;z['co']=[int(v) for v in co] if not np.isnan(co).any() else None;v=r.iloc[0];z['wx']=[None if np.isnan(x) else float(x) for x in(v.wind,v.wave)]
                if P0 is not None: z['pre']=before(m,X[q],C1[q],N2,P0[q],p,f,r,[run.get((rid,i)) for i in range(6)] if mo>1 else None,ot.zval(ot.load(rid),rid[9:11],m.sd) if mo==3 else None)
            out[rid]=z
    return out
def get(rows,past=False):
    """past=True: 終わったレース。締切前に作った理由を使い、なければ1回だけ計算する（確率が保存値と一致しなければ出さない）"""
    try: Z=json.load(open(CF,encoding='utf-8'))
    except Exception: Z={}
    new=[d for d in rows if Z.get(d['rid'],{}).get('t')!=d['予想時刻']]
    if new:
        try:
            n=build(new)
            for d in new: Z.pop(d['rid'],None)
            if past: n={d['rid']:n.get(d['rid']) or dict(t=d['予想時刻'],no=1) for d in new}
            Z|=n;json.dump(Z,open(CF+'.tmp','w',encoding='utf-8'),ensure_ascii=False);os.replace(CF+'.tmp',CF)
        except Exception as e: print('理由の計算を飛ばしました',repr(e),flush=True)
    return {d['rid']:Z[d['rid']] for d in rows if Z.get(d['rid'],{}).get('t')==d['予想時刻'] and 'no' not in Z[d['rid']]}
def shown(d):
    """画面に出す買い目（確率の高い順）。5点に戻す前に締め切った45%以上のレースだけ7点"""
    from .pick import LINE,kof
    if d['合計確率']<LINE or kof(d['締切'])==5: return d['買い目'].split(' / ')
    return ['-'.join(str(v+1) for v in C[c]) for c in np.argsort(-np.asarray(d['P']),kind='stable')[:kof(d['締切'])]]
b=lambda i:f'<i class=n{i+1}>{i+1}</i>号艇'
def page(d,z,run={},past=False):
    """表示用のHTML"""
    p=np.asarray(d['P'],float);p=p/p.sum();p1=np.bincount(CA[:,0],p,6);o=np.argsort(-p1);f,g=int(o[0]),int(o[1]);x=CA[:,0]==f;p2=np.bincount(CA[x,1],p[x],6)/p1[f];s=np.argsort(-p2)[:2]
    a=p1[f]*100;form=('が逃げ切る形' if f==0 else 'が先頭に立つ形')
    near=p1[f]-p1[g]<.08
    t=f"{b(f)}と{b(g)}がほぼ互角です（1着{a:.0f}%と{p1[g]*100:.0f}%）。" if near else f"{b(f)}{form}が本線です（1着{a:.0f}%）。" if a>=50 else f"{b(f)}がやや有利ですが、混戦です（1着{a:.0f}%）。"
    t+=f"{b(f)}が勝つ場合の2着は、{b(s[0])}（{p2[s[0]]*100:.0f}%）か{b(s[1])}（{p2[s[1]]*100:.0f}%）が有力です。"+('' if near else f'崩れるなら{b(g)}の1着です（{p1[g]*100:.0f}%）。')
    k=[c.split('-') for c in shown(d)];n={}
    for c in k: n[int(c[0])-1]=n.get(int(c[0])-1,0)+1
    pk='、'.join(f'{b(i)}の1着が{v}点' for i,v in sorted(n.items(),key=lambda u:-u[1]))
    h=f"<h4>レースの流れ</h4><p>{t}</p>"
    if z:
        e=[]
        if z.get('co') and z['co']!=[1,2,3,4,5,6]: e.append('展示では、枠と違うコースに入った艇がいます：'+'、'.join(f'{b(i)}が{c}コース' for i,c in enumerate(z['co']) if c!=i+1)+'。')
        if z.get('wx') and z['wx'][0] is not None and z['wx'][0]>=5: e.append(f"風が{z['wx'][0]:.0f}mと強めです。")
        if e: h+=f"<p>{''.join(e)}</p>"
    rr=[(i,run[(d['rid'],i)]) for i in dict.fromkeys([f,int(s[0]),int(s[1]),g]) if (d['rid'],i) in run]
    if rr: h+="<h4>選手の今日の流れ</h4><p>"+'<br>'.join(f'{b(i)}：{rt(v)}' for i,v in rr)+'</p>'+('' if gen(d)>1 else '<p class=nt>この前走は、まだ確率に入っていません。直前予想で入れます。</p>' if d['種別']!='最終' and not past else '<p class=nt>この予想の確率には、前走は入っていません。</p>')
    h+=f"<h4>この{len(k)}点にした理由</h4><p>120通りのうち、当たる確率が高い順の{len(k)}組です。{'5点の合計確率が45%以上なので、7点にしています。' if len(k)>5 else ''}{pk}です。</p>"
    if z:
        if z['why']: h+=f"<p><b>{b(f)}を1着の軸にした理由</b><br>{'<br>'.join('・'+v for v in z['why'])}</p>"
        if z.get('riv') and z['riv'][1]: h+=f"<p><b>{b(z['riv'][0])}の1着もある理由</b><br>{'<br>'.join('・'+v for v in z['riv'][1])}</p>"
        for c,v in z['sec']:
            if v: h+=f"<p><b>{b(c)}が2着に来やすい理由</b><br>{'<br>'.join('・'+u for u in v)}</p>"
        if z['bad']: h+=f"<p><b>{b(f)}の不安なところ</b><br>・{z['bad'][0]}</p>"
        h+='<p class=nt>理由は、モデルが確率を出すときに重く見た項目です。</p>'
    else: h+='<p class=nt>予想の後に元の数字が変わったため、くわしい理由は出せません。'+('' if d['種別']=='最終' or past else '直前予想に更新されると出ます。')+'</p>'
    return h
def pre_page(d,k,z,adj,win=()):
    """直前予想のタブ。k: 変更前（仮）の予想"""
    if int(d['直前情報'])!=1: return '<h4>直前予想で変えたこと</h4><p>直前情報が締切に間に合わなかったため、展示の結果は入っていません。</p>'
    h='<h4>直前予想で変えたこと</h4>'
    if k:
        A,B=shown(k),shown(d);i=[x for x in B if x not in A];o=[x for x in A if x not in B];sp=lambda L:'<div class=k>'+''.join(f"<span{' class=w' if x in win else ''}>{x}</span>" for x in L)+'</div>'
        if len(A)!=len(B): h+=f"<p>5点の合計確率が45%{'以上になったため、5点から7点に増やしました' if len(B)>5 else 'を下回ったため、7点から5点に減らしました'}。</p>"
        h+=((f'<p>入れた組</p>{sp(i)}' if i else '')+(f'<p>外した組</p>{sp(o)}' if o else '')) if i or o else f'<p>買い目は、仮の予想と同じ{len(B)}点です。</p>'
        h+=f"<p>5点のどれかが当たる見込み：{adj(k)*100:.0f}% → <b>{adj(d)*100:.0f}%</b></p>"
    h+='<h4>どこを見て変えたか</h4>'
    if z and z.get('pre') is not None:
        for i,up,t,a,c in z['pre']: h+=f"<p><b>{b(i)}を{'上げた' if up else '下げた'}</b>（3着以内 {a}% → {c}%）<br>{'<br>'.join('・'+x for x in t) if t else '・この艇だけの目立つ理由はなく、ほかの艇の評価が変わった影響です' }</p>"
        if not z['pre']: h+='<p>直前情報を入れても、どの艇の評価もほとんど変わりませんでした。</p>'
        w=z.get('wx') or [None,None]
        if w[0] is not None: h+=f"<p>水面は、風{w[0]:.0f}m"+(f"、波{w[1]:.0f}cm" if w[1] is not None else '')+'です。これも計算に入れています。</p>'
        h+='<p class=nt>％は、直前情報を入れる前と後の比較です。'+('仮の予想は、モーターの項目を足す前のモデルで作りました。組の入れ替わりには、その影響も含まれます。' if k and 'motor' not in str(k['モデル版']) else '')+'</p>'
    else: h+='<p class=nt>予想の後に元の数字が変わったため、くわしい理由は出せません。</p>'
    return h
