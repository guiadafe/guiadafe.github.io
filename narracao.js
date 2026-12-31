// Narração gravada: o texto se colore e um toque na palavra leva a voz até ela.
// Onde ainda não há gravação, o botão continua com a voz do aparelho.
(async()=>{
let indice;try{indice=await(await fetch('audio/indice.json',{cache:'no-cache'})).json()}catch(e){return}
const est=document.createElement('style');est.textContent=`w.lida{color:var(--accent)}w.agora{background:#f0c96a;color:#2b2a3a;border-radius:.2em}w.voz{cursor:pointer}
#narra{flex:0 0 auto;display:flex;gap:.45rem;justify-content:center;align-items:center;flex-wrap:wrap;background:var(--card);border-top:1px solid var(--rule);padding:.45rem}
#narra[hidden]{display:none}#narra button,#narra select{font:inherit;font-size:.95rem;padding:.3rem .75rem;border:1px solid var(--accent);border-radius:999px;background:var(--card);color:var(--accent)}`;
document.head.append(est);
const barra=document.createElement('div');barra.id='narra';barra.hidden=true;
barra.innerHTML='<button type="button" data-f="volta">−10 s</button><button type="button" data-f="toca">Pausar</button><button type="button" data-f="vai">+10 s</button><select aria-label="Velocidade"><option value="0.85">0,85×</option><option value="0.95">0,95×</option><option value="1" selected>1×</option><option value="1.15">1,15×</option><option value="1.3">1,3×</option></select><button type="button" data-f="fecha" aria-label="Fechar narração">✕</button>';
document.body.append(barra);
const vel=barra.querySelector('select'),bToca=barra.querySelector('[data-f=toca]');
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[^a-z0-9]/g,'');
const nome=t=>'cap'+String(t.dataset.cap).padStart(2,'0')+'_'+t.dataset.slug;
let atual=null,mexeu=0;
['wheel','touchmove'].forEach(e=>addEventListener(e,()=>mexeu=Date.now(),{passive:true}));

function embrulha(sec){
 const palavras=[];
 sec.querySelectorAll('.slide').forEach((sl,k)=>sl.querySelectorAll('.texto').forEach(tx=>{
  const w=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT,{acceptNode:n=>n.parentElement.closest('svg,script,style,figure')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT});
  const nos=[];while(w.nextNode())nos.push(w.currentNode);
  nos.forEach(no=>{if(!no.data.trim())return;const f=document.createDocumentFragment();
   no.data.split(/(\s+)/).forEach(p=>{if(!p)return;if(!norm(p)){f.append(p);return}const e=document.createElement('w');e.textContent=p;f.append(e);palavras.push({e,k,n:norm(p)})});
   no.replaceWith(f)})}));
 return palavras}

// casa cada palavra da tela com a palavra falada; o que sobra (citações por extenso, latim) fica entre as vizinhas
function alinha(pal,tempos){
 const falado=[];tempos.forEach(([a,b,w])=>w.split(' ').forEach(p=>{if(norm(p))falado.push({a,b,n:norm(p)})}));
 let j=0,soltas=0,achadas=0;
 pal.forEach((p,i)=>{const alcance=Math.min(falado.length,j+40+soltas*2),prox=pal[i+1]&&pal[i+1].n;
  for(let k=j;k<alcance;k++){if(falado[k].n!==p.n)continue;
   if(k===j||(falado[k+1]&&falado[k+1].n===prox)){p.t=falado[k].a;j=k+1;soltas=0;achadas++;return}}
  soltas++});
 let i=0;while(i<pal.length){if(pal[i].t!=null){i++;continue}
  let m=i;while(m<pal.length&&pal[m].t==null)m++;
  const ini=i?pal[i-1].t:0,fim=m<pal.length?pal[m].t:(falado.length?falado[falado.length-1].b:ini);
  for(let q=i;q<m;q++)pal[q].t=ini+Math.max(0,fim-ini)*(q-i+1)/(m-i+1);i=m}
 return pal.length?achadas/pal.length:0}

function carrega(sec){
 if(sec.narr)return sec.narr;
 return sec.narr=(async()=>{
  const tempos=await(await fetch('audio/t/'+nome(sec)+'.json?v='+indice[nome(sec)])).json();
  const a=new Audio('audio/'+nome(sec)+'.mp3?v='+indice[nome(sec)]);a.preload='none';
  const pal=embrulha(sec),n={sec,a,pal,i:-1,taxa:0};n.taxa=alinha(pal,tempos);sec.dataset.casadas=Math.round(n.taxa*100);
  pal.forEach((p,i)=>{if(p.e.closest('button,a,summary'))return;p.e.classList.add('voz');p.e.addEventListener('click',()=>{mexeu=0;toca(n,p.t/1000)})});
  a.addEventListener('play',()=>{bToca.textContent='Pausar';rotulos();quadro()});
  a.addEventListener('pause',()=>{if(atual===n){bToca.textContent='Ouvir';rotulos()}});
  a.addEventListener('ended',()=>fecha());
  return n})().catch(e=>{sec.narr=null;throw e})}

function rotulos(){document.querySelectorAll('button.ouvir[data-gravado]').forEach(b=>{const n=atual;
 b.textContent=n&&!n.a.paused&&b.closest('.tema')===n.sec&&+b.dataset.k===n.slide?'⏸ Pausar':'▶ Ouvir este trecho'})}
function pinta(n){
 const ms=n.a.currentTime*1000+30;let l=0,h=n.pal.length;while(l<h){const m=(l+h)>>1;if(n.pal[m].t<=ms)l=m+1;else h=m}
 const i=l-1;if(i===n.i)return;
 for(let q=Math.max(0,Math.min(i,n.i));q<=Math.max(i,n.i)&&q<n.pal.length;q++){n.pal[q].e.classList.toggle('lida',q<i);n.pal[q].e.classList.toggle('agora',q===i)}
 n.i=i;const p=n.pal[i];if(!p)return;
 if(n.slide!==p.k){n.slide=p.k;rotulos()}
 if(n.a.paused||tema!==n.sec||Date.now()-mexeu<4000)return;
 if(p.k!==slideNaTela())ir(p.k);
 const sl=p.e.closest('.slide'),r=p.e.getBoundingClientRect(),s=sl.getBoundingClientRect();
 if(r.top<s.top+40||r.bottom>s.bottom-60)sl.scrollBy({top:r.top-s.top-s.height/3,behavior:'smooth'})}
const slideNaTela=()=>Math.round(tema.querySelector('.trilho').scrollLeft/(tema.querySelector('.trilho').clientWidth||1));
function quadro(){const n=atual;if(!n||n.a.paused)return;if(tema!==n.sec){n.a.pause();barra.hidden=true;return}pinta(n);requestAnimationFrame(quadro)}
function toca(n,seg){
 if(window.speechSynthesis)parar();
 if(atual&&atual!==n)limpa(atual);atual=n;barra.hidden=false;n.a.playbackRate=+vel.value;
 const vai=()=>{if(seg!=null){n.a.currentTime=seg;pinta(n)}};
 if(n.a.readyState>0)vai();else n.a.addEventListener('loadedmetadata',vai,{once:true});
 n.a.play().catch(()=>{})}
function limpa(n){n.a.pause();n.pal.forEach(p=>p.e.classList.remove('lida','agora'));n.i=-1}
function fecha(){if(atual)limpa(atual);atual=null;barra.hidden=true;rotulos()}

barra.addEventListener('click',e=>{const f=e.target.dataset.f;if(!atual||!f)return;const a=atual.a;
 if(f==='toca'){a.paused?toca(atual):a.pause()}else if(f==='fecha')fecha();else{a.currentTime=Math.max(0,a.currentTime+(f==='vai'?10:-10));pinta(atual)}});
vel.onchange=()=>{if(atual)atual.a.playbackRate=+vel.value};

temas.forEach(sec=>{if(!indice[nome(sec)])return;
 // o trecho aberto já fica pronto: um toque na palavra começa a voz ali, sem precisar do botão
 const prepara=()=>{if(!sec.hidden)carrega(sec).catch(()=>{})};
 new MutationObserver(prepara).observe(sec,{attributes:true,attributeFilter:['hidden']});prepara();
 sec.querySelectorAll('.slide').forEach((sl,k)=>{const velho=sl.querySelector('.ouvir');if(!velho)return;
  const b=velho.cloneNode(true);velho.replaceWith(b);b.hidden=false;b.dataset.gravado='1';b.dataset.k=k;
  b.onclick=async()=>{const n=await carrega(sec);
   if(atual===n&&n.slide===k&&!n.a.paused){n.a.pause();return}
   const p=n.pal.find(p=>p.k===k);n.slide=k;mexeu=0;toca(n,k&&p?p.t/1000:0)}})});
})();
