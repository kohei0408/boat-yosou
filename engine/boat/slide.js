(function(){
var K='boat_slide___DAY__',S={};try{S=JSON.parse(sessionStorage.getItem(K)||'{}')||{}}catch(e){}
document.querySelectorAll('.sl').forEach(function(s){
  var li=s.closest('li'),r=li.dataset.r,bs=li.querySelectorAll('.sw button'),pg=s.children,cur=Math.min(S[r]||0,s.children.length-1),tm;
  function mark(){bs.forEach(function(b,i){b.setAttribute('aria-pressed',String(i===cur))});if(pg[cur].offsetHeight)s.style.height=pg[cur].offsetHeight+'px'}
  function keep(){if(cur)S[r]=cur;else delete S[r];try{sessionStorage.setItem(K,JSON.stringify(S))}catch(e){}}
  function go(i,m){cur=i;mark();s.scrollTo({left:i*s.clientWidth,behavior:m||'auto'})}
  bs.forEach(function(b,i){b.addEventListener('click',function(e){e.stopPropagation();go(i,matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth');keep()})});
  s.addEventListener('scroll',function(){clearTimeout(tm);tm=setTimeout(function(){if(!s.clientWidth)return;var i=Math.round(s.scrollLeft/s.clientWidth);if(i!==cur){cur=i;keep()}mark()},90)},{passive:true});
  new MutationObserver(function(){if(li.classList.contains('o'))go(cur)}).observe(li,{attributes:true,attributeFilter:['class']});
  addEventListener('resize',function(){if(li.classList.contains('o'))go(cur)});
  if(li.classList.contains('o'))go(cur);
});
})()
