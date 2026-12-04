import {select,delta} from './series.mjs';
import {csv} from '../model.mjs';

const $=id=>document.getElementById(id);
const set=(id,value)=>{$(id).textContent=value};
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const ids=['mode','origin','dest','price','product','start','end'];
const controls=()=>Object.fromEntries(ids.map(k=>[k,$(k).value]));
const fmt=new Intl.NumberFormat('en-CA',{maximumFractionDigits:1});
const number=n=>n==null?'—':fmt.format(n);
const money=n=>n==null?'Unavailable':'$'+number(n)+' M';
const signed=(n,suffix)=>n==null?'—':(Math.round(n*10)>0?'+':'')+number(n)+suffix;
let data, pending=0, last={}, exported;
const cache=new Map();
async function load(path){
  const r=await fetch(path);
  if(!r.ok)throw Error('Could not read '+path);
  return r.json();
}
function options(id,map,value,fallback){
  $(id).replaceChildren(...Object.entries(map).map(([key,label])=>new Option(label,key)));
  $(id).value=Object.hasOwn(map,value)?value:fallback;
}
function urlFor(obj){
  const u=new URL(location.href);
  u.search='';u.hash='';
  for(const id of ids)if(id!==(obj.mode==='routes'?'price':'dest'))u.searchParams.set(id,obj[id]);
  return u;
}
function configure(wanted,changed=''){
  const route=wanted.mode==='routes', places={...data.places};
  if(route)delete places.CA;
  $('mode').value=route?'routes':'totals';
  options('origin',places,wanted.origin,route?'BC':'CA');
  const origin=$('origin').value;
  const destinations={...data.places};delete destinations.CA;delete destinations[origin];
  options('dest',destinations,wanted.dest,origin==='AB'?'BC':'AB');
  $('dest-wrap').hidden=$('swap').hidden=!route;
  $('price-wrap').hidden=route;
  const prices={current:'Current dollars'};
  if(origin!=='CA')prices.real='Price adjusted · chained 2017 dollars';
  options('price',prices,wanted.price,'current');
  const products={'1':'Goods and services','2':'Goods','3':'Services'};
  if(route)for(const [id,label] of Object.entries(data.products))if(!products[id])products[id]=label;
  options('product',products,wanted.product,'1');
  const years=route?data.routeYears:data.years;
  let end=Number(wanted.end),start=Number(wanted.start);
  if(!years.includes(end)||changed==='mode')end=years.at(-1);
  if(!years.includes(start)||changed==='mode')start=end-1;
  if(start>=end){
    if(changed==='start'||end===years[0]){start=Math.min(start,years.at(-2));end=start+1;}
    else start=end-1;
  }
  for(const [id,list,year] of [['start',years.slice(0,-1),start],['end',years.slice(1),end]]){
    $(id).replaceChildren(...list.toReversed().map(y=>new Option(y,y)));
    $(id).value=year;
  }
  set('note',route?'Province pairs extend through '+data.routeLatest+' at current basic prices. Choose a product to narrow this route.'
    :origin==='CA'?'Choose one province or territory to adjust for prices. The national series is available in current dollars.'
    :'Annual exports to the rest of Canada. Switch prices to compare dollar growth with changes in volume.');
  last=controls();
  draw(last);
}
async function draw(c){
  const token=++pending, routes=c.mode==='routes', place=data.places[c.origin];
  $('result').hidden=true;$('retry').hidden=true;
  set('status','Opening figures…');
  try{
    if(routes&&!cache.has(c.origin))cache.set(c.origin,await load(c.origin+'.json'));
    if(token!==pending)return;
    const {selected,ranking,years}=select({...data,pairs:cache.get(c.origin)},c);
    const heading=routes?place+' → '+data.places[c.dest]:c.origin==='CA'?'Trade within Canada':place+' → rest of Canada';
    const product=$('product').selectedOptions[0].textContent;
    const prices=routes?'Current basic prices':$('price').selectedOptions[0].textContent;
    const source=routes?'12-10-0088-01':'36-10-0222-01';
    set('heading',heading);set('scope',product+' · '+prices+' · Millions of CAD');
    set('first',c.start);set('last',c.end);set('a',money(selected.a));set('b',money(selected.b));
    set('change',signed(selected.percent,'%'));
    set('diff',selected.amount==null?'Both years need figures.':signed(selected.amount,' million CAD')+(selected.a===0?' · No percentage from zero.':''));
    set('context',routes?'These estimates end in '+data.routeLatest+'. Select annual totals for newer figures across all Canadian destinations.'
      :c.price==='real'?'These figures adjust for price changes. Other factors can also affect the volume traded.'
      :'Both prices and volumes can move this figure. A change alone cannot establish the effect of trade reforms.');
    if(!routes && c.origin!=='CA'){
      const alternative=c.price==='real'?'current':'real';
      const values=data.totals[[c.origin,alternative,c.product].join('-')];
      const other=delta(values[c.start],values[c.end]);
      const compare=el('a',(alternative==='real'?'Adjusted for prices':'In current dollars')+' · '+signed(other.percent,'%')+' over the same period');
      compare.href=urlFor({...c,price:alternative});
      $('context').prepend(compare,el('br'));
    }
    $('breadth').hidden=routes||c.origin!=='CA';
    if(!$('breadth').hidden){
      const provinces=Object.keys(data.places).filter(code=>!['CA','YT','NT','NU'].includes(code));
      const growth=provinces.map(code=>{
        const values=data.totals[[code,'real',c.product].join('-')];
        return {code,...delta(values[c.start],values[c.end])};
      }).sort((a,b)=>(b.percent??-Infinity)-(a.percent??-Infinity));
      const up=growth.filter(r=>r.amount>0).length,down=growth.filter(r=>r.amount<0).length;
      const flat=growth.filter(r=>r.amount===0).length;
      $('breadth').querySelector('summary').textContent='After adjusting for prices, exports rose in '+up+' of '+provinces.length+' provinces from '+c.start+' to '+c.end+' ('+down+' down, '+flat+' unchanged). See each province';
      $('breadth').querySelector('ul').replaceChildren(...growth.map(r=>{
        const li=el('li'),a=el('a',data.places[r.code]+' · '+signed(r.percent,'%'));
        a.href=urlFor({...c,origin:r.code,price:'real'});li.append(a);return li;
      }));
    }
    const max=Math.max(0,...years.map(([,v])=>v??0));
    set('units','Bar length shows millions of Canadian dollars, from zero to '+number(max)+'. Orange marks the comparison years. A dash means no published figure.');
    const bars=years.toReversed().map(([year,value])=>{
      const row=el('div',null,'year'+([c.start,c.end].includes(String(year))?' selected':'')+(value==null?' missing':''));
      const track=el('span',null,'track');track.setAttribute('aria-hidden','true');
      if(value>0){const bar=el('i');bar.style.width=(100*value/max)+'%';track.append(bar)}
      row.append(el('span',year),track,el('span',number(value)));return row;
    });
    $('history').replaceChildren(...bars);
    set('rank-title',routes?'Where else did '+place+' sell?':'Compare provinces and territories');
    set('rank-note',product+' · '+prices+' · Millions of CAD. Select a place to see its history.');
    set('place',routes?'Destination':'Origin');set('before',c.start);set('after',c.end);
    $('ranking').replaceChildren(...ranking.map(r=>{
      const tr=el('tr'),th=el('th'),a=el('a',data.places[r.place]);
      th.scope='row';a.href=urlFor({...c,[routes?'dest':'origin']:r.place});
      th.append(a);tr.append(th,el('td',number(r.a)),el('td',number(r.b)),el('td',signed(r.percent,'%')));
      return tr;
    }));
    exported=[['Statistics Canada table','Retrieved','Origin','Destination','Product','Prices','Year','CAD millions'],
      ...years.map(([year,value])=>[source,data.retrieved,place,routes?data.places[c.dest]:'Other provinces and territories',product,prices,year,value])];
    const url=urlFor(c);$('link').href=url;window.history.replaceState(null,'',url);
    set('status','');$('result').hidden=false;
  }catch{
    if(token!==pending)return;
    set('status','The selected trade figures could not be read. Retry or choose another origin.');$('retry').hidden=false;
  }
}
for(const id of ids)$(id).onchange=()=>configure({...last,[id]:$(id).value},id);
$('canada').onclick=()=>configure({});
$('ns').onclick=()=>configure({origin:'NS',price:'real'});
$('bc').onclick=()=>configure({mode:'routes',origin:'BC',dest:'AB'});
$('swap').onclick=()=>configure({...last,origin:last.dest,dest:last.origin});
$('retry').onclick=()=>data?draw(last):start();
$('save').onclick=()=>{
  const a=el('a');a.download='trade-'+last.origin+'-'+(last.mode==='routes'?last.dest:'rest')+'-'+last.product+'.csv';
  a.href=URL.createObjectURL(new Blob([csv(exported)],{type:'text/csv;charset=utf-8'}));a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
};
async function start(){
  for(const id of [...ids,'canada','ns','bc'])$(id).disabled=true;
  try{
    data=await load('annual.json');
    configure(Object.fromEntries(new URLSearchParams(location.search)));
    for(const id of [...ids,'canada','ns','bc'])$(id).disabled=false;
  }catch{set('status','The annual trade file could not be opened. Please retry.');$('retry').hidden=false;}
}
start();
