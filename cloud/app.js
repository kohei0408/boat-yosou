(function(){
var K='boat_app_'+document.body.dataset.day,S={},at=document.body.dataset.at,touch=0,up=document.getElementById('up'),B=document.querySelectorAll('#tb button');
try{S=JSON.parse(sessionStorage.getItem(K)||'{}')||{}}catch(e){}S.y=S.y||{};
function save(){S.y[S.v]=scrollY;try{sessionStorage.setItem(K,JSON.stringify(S))}catch(e){}}
function show(v){S.v=v;B.forEach(function(b){var o=b.dataset.v===v;b.setAttribute('aria-pressed',String(o));document.getElementById('v-'+b.dataset.v).hidden=!o});dispatchEvent(new Event('resize'));scrollTo(0,S.y[v]||0)}
B.forEach(function(b){b.addEventListener('click',function(){if(b.dataset.v===S.v){scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});return}save();show(b.dataset.v);save()})});
if('scrollRestoration' in history)history.scrollRestoration='manual';
show(document.getElementById('v-'+S.v)?S.v:'now');addEventListener('pagehide',save);
['touchstart','scroll','click'].forEach(function(e){addEventListener(e,function(){touch=Date.now()},{passive:true})});
/* 更新が止まっている時は、古い予想だと分かるようにする */
function age(){var m=(Date.now()-Date.parse(at))/60000,live=document.querySelector('#l60 li[data-t]'),l=!!live&&m>25;up.className=l?'late':'';up.textContent=at.slice(11,16)+' 更新'+(l?'（遅れています）':'')}
/* 新しい版が出ていれば、操作していない時に読み直す。開いた行・タブ・位置は残る */
function check(){age();if(document.hidden)return;fetch('version.json?'+Date.now(),{cache:'no-store'}).then(function(r){return r.json()}).then(function(v){if(v.at===at||Date.now()-touch<6000)return;return fetch(location.pathname,{cache:'reload'}).then(function(r){return r.ok?r.text():''}).then(function(t){if(t.indexOf(v.at)<0||Date.now()-touch<6000)return;save();location.reload()})}).catch(function(){})}
if(!/\d{8}\.html$/.test(location.pathname)){check();setInterval(check,45000);document.addEventListener('visibilitychange',function(){if(!document.hidden)check()})}else up.textContent='この日の最終結果';
})()
