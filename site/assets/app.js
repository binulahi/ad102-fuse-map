function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
function makeTable(el,cfg){fetch(cfg.url).then(r=>r.json()).then(rows=>{
el.innerHTML='<input placeholder="Search '+rows.length+' rows…"><div class=tbody></div><button class=more style="display:none">Show more</button>';
const inp=el.querySelector('input'),tb=el.querySelector('.tbody'),more=el.querySelector('.more');let q='',sk=null,dir=1,lim=60;
function render(){let d=rows.filter(r=>!q||Object.values(r).some(v=>String(v).toLowerCase().includes(q)));
if(sk){d=d.slice().sort((a,b)=>{let x=a[sk],y=b[sk],nx=parseFloat(x),ny=parseFloat(y);return(!isNaN(nx)&&!isNaN(ny))?(nx-ny)*dir:String(x).localeCompare(String(y))*dir});}
tb.innerHTML='<table class=data><thead><tr>'+cfg.cols.map(c=>'<th data-k="'+c[0]+'">'+esc(c[1])+(sk===c[0]?(dir>0?' ▲':' ▼'):'')+'</th>').join('')+'</tr></thead><tbody>'
+d.slice(0,lim).map(r=>'<tr>'+cfg.cols.map(c=>'<td>'+esc(r[c[0]]??'')+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
more.style.display=d.length>lim?'block':'none';more.textContent='Show more ('+(d.length-lim)+' remaining)';
tb.querySelectorAll('th').forEach(th=>th.onclick=()=>{let k=th.dataset.k;dir=(sk===k)?-dir:1;sk=k;render()});}
inp.oninput=()=>{q=inp.value.toLowerCase();lim=60;render()};more.onclick=()=>{lim+=200;render()};render();});}
function initTabs(){const pd=window.PD||[];document.querySelectorAll('#tabs button').forEach(b=>b.onclick=()=>{
document.querySelectorAll('#tabs button').forEach(x=>x.classList.remove('on'));document.querySelectorAll('.tabpane').forEach(x=>x.classList.remove('on'));
b.classList.add('on');document.getElementById('tab-'+b.dataset.tab).classList.add('on');});
makeTable(document.getElementById('table-registers'),{url:'data/register_map.json',cols:[['name','Register'],['address','Address'],['width','Width'],['kind','Kind'],['class_flags','Class']]});
makeTable(document.getElementById('table-fields'),{url:'data/register_fields.json',cols:[['field','Field'],['address','Address'],['hi','Hi'],['lo','Lo'],['width','Width'],['class_flags','Class']]});
makeTable(document.getElementById('table-fixed'),{url:'data/fixed_row_map.json',cols:[['name','Field'],['address','Address'],['width','Width'],['pri_slices','PRI slices'],['red_slices','RED slices']]});
makeTable(document.getElementById('table-security'),{url:'data/security_registers.json',cols:[['name','Register'],['address','Address'],['class_flags','Class']].concat(pd.map(p=>['value_'+p,'value '+p.slice(0,6)]))});
makeTable(document.getElementById('table-row0'),{url:'data/row0.json',cols:[['bit','Bit']].concat(pd.map(p=>['value_'+p,'value '+p.slice(0,6)]))});}
function initChain2(id,url){const c=document.getElementById(id);if(!c)return;const ctx=c.getContext('2d');
fetch(url).then(r=>r.json()).then(rows=>{function draw(){const dpr=devicePixelRatio||1,w=c.clientWidth,h=64;c.width=w*dpr;c.height=h*dpr;c.style.height=h+'px';ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
const n=rows.length,bw=w/n;let span=null;function flush(){if(!span)return;ctx.fillStyle=span.attr?'#2ea043':'#30363d';ctx.fillRect(span.x,8,Math.max(bw,span.w),48);span=null;}
rows.forEach((r,i)=>{let a=r.status==='attributed';if(!span||span.attr!==a){flush();span={x:i*bw,w:bw,attr:a}}else span.w+=bw});flush();
c.onmousemove=e=>{const rc=c.getBoundingClientRect(),i=Math.min(rows.length-1,Math.max(0,Math.floor((e.clientX-rc.left)/rc.width*rows.length))),r=rows[i];c.title='bit '+r.bit+' · '+(r.field||'unattributed');};}
draw();addEventListener('resize',draw);});}
window.PD=["1f7486178ce1cfbd", "37c373b35d36e62e", "9f65b6b1fb85f446", "df9c093c4205bdb5"];