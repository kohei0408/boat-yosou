(function(){
var K='boat_votes___DAY__',M={},ok=true,open=null,$=function(i){return document.getElementById(i)};
function load(){try{M=JSON.parse(localStorage.getItem(K)||'{}')||{}}catch(e){ok=false}}
function save(){try{localStorage.setItem(K,JSON.stringify(M));ok=true}catch(e){ok=false}}
function row(r){return document.querySelector('li[data-r="'+r+'"]')}
function picks(x){return [].map.call(x.querySelector('.k:not(.hb)').querySelectorAll('span'),function(s){return s.textContent.trim()})}
function el(t,c,s){var e=document.createElement(t);if(c)e.className=c;if(s)e.textContent=s;return e}
function combo(s){return s.split(' ')[0]}
function draw(){
  var now=Date.now(),L=Object.keys(M).map(function(r){return Object.assign({r:r,past:Date.parse(M[r].t)<=now},M[r])});
  L.sort(function(a,b){return a.past-b.past||(a.past?-1:1)*(Date.parse(a.t)-Date.parse(b.t))});
  document.querySelectorAll('li[data-r] .v input').forEach(function(i){i.checked=!!M[i.closest('li').dataset.r]});
  var c=$('vc'),p=$('vp'),sx=c.scrollLeft;c.textContent='';p.textContent='';
  $('vn').textContent=L.length?'投票したレース '+L.length+'（横にスクロールできます）':'レース名の左の四角にチェックを入れると、ここに残ります。';
  L.forEach(function(v){
    var x=row(v.r),w=x&&x.dataset.w?x.dataset.w.split('|'):[],hit=v.k.some(function(s){return w.indexOf(combo(s))>=0}),b=el('button',hit?'hit':v.past?'past':x&&x.dataset.f?'':'pre',v.n);
    b.type='button';b.id='v'+v.r;b.setAttribute('aria-expanded',String(open===v.r));b.setAttribute('aria-controls','vp');
    b.onclick=function(){open=open===v.r?null:v.r;draw();$('v'+v.r).focus({preventScroll:true})};c.appendChild(b);
    if(open!==v.r)return;
    p.appendChild(el('p','',v.t.slice(11,16)+' 締切　チェックした時の買い目'));
    var k=el('div','k');v.k.forEach(function(s){k.appendChild(el('span',w.indexOf(combo(s))>=0?'w':'',s))});p.appendChild(k);paint(p);
    if(w.length)p.appendChild(el('p','','結果 '+w.join('、')+'（'+x.dataset.y+'） '+(hit?'当たり':'外れ')));
    else{
      if(v.past)p.appendChild(el('p','','結果待ち'));
      var u=document.querySelector((v.k.length>5?'#l45':'#l60')+' li[data-r="'+v.r+'"]')||x;
      if(u){var q=picks(u),o=v.k.map(combo),a=q.map(combo).slice(0,o.length),add=a.filter(function(z){return o.indexOf(z)<0}),del=o.filter(function(z){return a.indexOf(z)<0});
        if(a.length===o.length&&add.length)p.appendChild(el('p','ch','その後に予想が変わりました。入った組 '+add.join('、')+' ／ 外れた組 '+del.join('、')))}
    }
    var d=el('button','rm','チェックを外す');d.type='button';d.onclick=function(){load();delete M[v.r];open=null;save();draw()};p.appendChild(d);
  });
  c.scrollLeft=sx;
  if(!M[open])open=null;p.hidden=!open;
  if(!ok)$('vn').textContent='このブラウザではチェックを保存できません。ページを更新すると消えます。';
  document.documentElement.style.setProperty('--nh',document.querySelector('nav').offsetHeight-p.offsetHeight+'px');
}
document.querySelectorAll('li[data-r] .v').forEach(function(l){
  l.addEventListener('click',function(e){e.stopPropagation()});
  l.querySelector('input').addEventListener('change',function(e){
    var x=l.closest('li'),r=x.dataset.r;if(ok)load();
    if(e.target.checked)M[r]={n:x.dataset.n,t:x.dataset.c,k:picks(x)};else{delete M[r];if(open===r)open=null}
    save();draw();var b=$('v'+r);if(b)$('vc').scrollLeft=b.offsetLeft-$('vc').offsetLeft-20;
  });
});
document.querySelectorAll('nav a').forEach(function(a){a.addEventListener('click',function(){open=null;draw()},true)});
addEventListener('storage',function(e){if(e.key===K){load();draw()}});addEventListener('resize',draw);load();draw();setInterval(function(){if(!$('vv').contains(document.activeElement))draw()},30000);
})()
