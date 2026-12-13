import {sections,months,stamp,clamp,dates,matrix,series,ranking,breakdown,monthRows,share,csv} from './model.mjs'
const $=id=>document.getElementById(id)
const fields=['province','flow','state','compare','product','mode','month','start','end','measure','rank']
const defaults={province:'ON',flow:'exports',state:'MI',compare:'OH',product:17,mode:'ytd',measure:'value',rank:'value'}
const demos={
  cars:defaults,
  energy:{province:'AB',state:'IL',compare:'TX',product:5},
  wood:{province:'BC',state:'WA',compare:'CA',product:9},
  food:{province:'QC',state:'IA',compare:'NY',product:4,flow:'imports'}
}
const el=(tag,label)=>{const n=document.createElement(tag);n.textContent=label;return n}
const exact=n=>n==null?'—':'$'+n.toLocaleString('en-CA')
const percent=n=>n==null?'—':n>0&&n<.01?'<0.01%':Number(n.toFixed(2))+'%'
function cash(n){
  if(n==null)return '—'
  const [div,unit]=n>=1e9?[1e9,'B']:n>=1e6?[1e6,'M']:n>=1e3?[1e3,'K']:[1,'']
  return '$'+Number((n/div).toFixed(2))+unit
}
function movement(delta){
  if(delta==null)return '—'
  return (delta>0?'+':delta<0?'−':'')+cash(Math.abs(delta))
}
const stateName=code=>code==='WA'?'Washington':meta.states[code]
const route=(code)=>isExport()?place()+' → '+stateName(code):stateName(code)+' → '+place()
const isExport=()=>s.flow==='exports'
const place=()=>meta.areas[s.province]
const ifShare=()=>s.measure==='share'
const period=year=>s.range.label+' '+year
const read=()=>Object.fromEntries(fields.map(k=>[k,$(k).value]))
const cache=new Map()
let meta,data,s,points,focusYear,version=0,expanded=false,allProducts=false
function options(id,items){
  $(id).replaceChildren(...items.map(([value,title])=>new Option(title,value)))
}
function pick(id,key,fallback){
  $(id).value=key
  if($(id).selectedIndex<0)$(id).value=fallback
}
function address(){
  const params=new URLSearchParams(read())
  params.set('year',focusYear)
  const path=location.pathname+'#'+params
  $('share').href=path
  if(location.pathname+location.search+location.hash!==path)history.replaceState(null,'',path)
}
function optionsForDates(settings,file){
  const coverage=meta.files[file]
  const validMonth=Number(settings.month)||coverage.last%12+1
  pick('month',validMonth,coverage.last%12+1)
  const range=dates(coverage,$('mode').value,Number($('month').value))
  $('month-label').hidden=$('mode').value==='year'
  const years=[]
  for(let i=range.min;i<=range.max;i++)years.push([i,i])
  options('start',years);options('end',years)
  pick('start',settings.start,range.min);pick('end',settings.end,range.max)
  if(+ $('start').value> +$('end').value)$('start').value=$('end').value
  $('window').textContent='Available months '+stamp(coverage.first)+' to '+stamp(coverage.last)+'. Each point uses '+(range.label==='Full year'?'a complete calendar year':range.label)+'.'
  return range
}
async function request(name){
  if(cache.has(name))return cache.get(name)
  const response=await fetch(name)
  if(!response.ok)throw Error('Unavailable')
  const result=matrix(await response.json(),meta)
  if(cache.size>=4)cache.delete(cache.keys().next().value)
  cache.set(name,result)
  return result
}
async function set(settings){
  const id=++version
  for(const key of ['province','flow','state','compare','product','measure','rank','mode']){
    pick(key,settings[key],defaults[key])
  }
  if($('state').value===$('compare').value)$('compare').value=$('state').value==='OH'?'MI':'OH'
  const filename=$('province').value+'-'+$('flow').value+'.json'
  const range=optionsForDates(settings,filename)
  const config=read()
  for(const key of ['start','end','product','month'])config[key]=Number(config[key])
  const waiting=!cache.has(filename)
  if(waiting){
    $('status').textContent='Opening '+meta.areas[config.province]+' '+config.flow+'…'
    $('status').hidden=false;$('app').setAttribute('aria-busy','true')
    $('app').inert=true
    $('retry').hidden=true
  }
  try{
    const fresh=await request(filename)
    if(version!==id)return
    data=fresh;s={...config,range}
    focusYear=clamp(Number(settings.year)||s.end,s.start,s.end)
    points=series(data[s.product],s)
    $('status').hidden=true;$('retry').hidden=true;$('app').hidden=false
    $('app').removeAttribute('aria-busy');$('app').inert=false
    draw()
  }catch(error){
    if(version===id)showError(error)
  }
}
function chosen(change,key=''){
  const settings={...read(),...change}
  if(['mode','month','province'].includes(key)){
    if(key==='province'){delete settings.start;if(settings.mode==='ytd')delete settings.month}
    delete settings.end
  }
  if(key==='start'&&+settings.start>+settings.end)settings.end=settings.start
  if(key==='state'&&settings.compare===settings.state)settings.compare=s.state
  if(key==='compare'&&settings.compare===settings.state)settings.state=s.compare
  if(['rank','measure'].includes(key))settings.year=focusYear
  return set(settings)
}
function showError(error){
  $('status').textContent='Unable to open this trade series. Retry or follow the Statistics Canada link below.'
  $('status').hidden=false;$('app').hidden=true;$('retry').hidden=false
  console.error(error)
}
function latestBlock(code,amount,fraction){
  const box=el('div','')
  box.append(el('span',stateName(code)),el('strong',cash(amount)),el('span',fraction==null?'Share unavailable':percent(fraction)+' of U.S. total'))
  return box
}
function draw(){
  address()
  const first=points[0],last=points.at(-1)
  $('scope').textContent=period(s.end)+' · '+(isExport()?'Domestic exports':'Imports')+' · Current CAD'
  $('heading').textContent=isExport()?place()+' to the United States':'From the United States into '+place()
  $('definition').textContent=sections[s.product]+' · '+(isExport()?'Canadian origin to last known state of destination.':'State of production to Canadian customs clearance. Final use may be elsewhere.')
  $('classification').textContent=s.product?meta.products[s.product]:'All goods combined, as published.'
  const gross=el('div','')
  gross.append(el('span','All U.S. partners'),el('strong',cash(last.gross)),el('span',period(s.end)))
  $('latest').replaceChildren(latestBlock(s.state,last.a,last.ap),latestBlock(s.compare,last.b,last.bp),gross)
  const state=stateName(s.state)
  const compare=stateName(s.compare)
  let finding=''
  if(last.a==null||last.b==null)finding='One or both series are unavailable for the final period.'
  else if(last.a===last.b)finding='Both partners have the same reported value at the published precision.'
  else finding=(last.a>last.b?state:compare)+' led '+(last.a>last.b?compare:state)+' by '+cash(Math.abs(last.a-last.b))+' in '+period(s.end)+'.'
  if(points.length>1&&first.ap!=null&&last.ap!=null){
    const shift=last.ap-first.ap
    finding+=' '+state+'’s share '+(Math.abs(shift)<.005?'was little changed':(shift>0?'rose':'fell')+' by '+Number(Math.abs(shift).toFixed(2))+' percentage points')+' since '+period(s.start)+'.'
  }
  $('finding').textContent=finding
  $('chart-title').textContent=(ifShare()?'Share of the selected U.S. total':'Value in current Canadian dollars')+' · '+s.range.label
  $('key').replaceChildren(el('span',state),el('span',compare))
  $('cursor').min=s.start;$('cursor').max=s.end;$('cursor').disabled=s.start===s.end
  drawChart();showYear()
  const heads=el('tr','')
  for(const v of ['Year',state,compare,'All U.S. partners'])heads.append(el('th',v))
  $('fig-head').replaceChildren(heads)
  $('figures').replaceChildren(...points.map(p=>{
    const tr=el('tr','')
    tr.append(el('th',p.year))
    for(const [value,pct] of [[p.a,p.ap],[p.b,p.bp],[p.gross]]){
      const td=el('td',exact(value))
      if(pct!==undefined)td.append(el('small',percent(pct)))
      tr.append(td)
    }
    return tr
  }))
  drawRanks()
}
const svg=(tag,attrs,label)=>{
  const n=document.createElementNS('http://www.w3.org/2000/svg',tag)
  for(const [key,val] of Object.entries(attrs))n.setAttribute(key,val)
  if(label!==undefined)n.textContent=label
  return n
}
function drawChart(){
  if(!points||$('app').hidden)return
  const width=Math.max(220,$('plot').clientWidth),height=width<440?190:242
  const left=67,right=width-22,top=16,bottom=height-27
  const keys=ifShare()?['ap','bp']:['a','b']
  const values=points.flatMap(p=>keys.map(k=>p[k])).filter(Number.isFinite)
  if(!values.length){
    $('plot').replaceChildren(el('p','No observations for these months. Try all merchandise or another period.'))
    return
  }
  const ceiling=Math.max(1,...values)
  const scale=10**Math.floor(Math.log10(ceiling))
  const max=Math.ceil(ceiling/scale)*scale
  const x=i=>left+(right-left)*(points.length===1 ? 0.5 : i/(points.length-1))
  const y=v=>bottom-(bottom-top)*v/max
  const graph=svg('svg',{width:'100%',height,viewBox:'0 0 '+width+' '+height,role:'img','aria-label':$('chart-title').textContent+'. Explore the year slider or the table below for exact figures.'})
  for(let j=0;j<=4;j++){
    const v=max*j/4
    graph.append(svg('line',{x1:left,x2:right,y1:y(v),y2:y(v),stroke:'#dce4ea'}))
    graph.append(svg('text',{x:left-7,y:y(v)+4,'text-anchor':'end'},ifShare()?percent(v):cash(v)))
  }
  const ticks=Math.min(Math.max(2,Math.floor((right-left)/55)),points.length)
  for(let i=0;i<ticks;i++){
    const k=ticks===1?0:Math.round((points.length-1)*i/(ticks-1))
    graph.append(svg('text',{x:x(k),y:height-5,'text-anchor':'middle'},points[k].year))
  }
  const marks=svg('g',{id:'marker'})
  graph.append(marks)
  keys.forEach((key,idx)=>{
    const color=idx?'#b04b0d':'#125692'
    let path='',pen=false
    for(let i=0;i<points.length;i++){
      const v=points[i][key]
      if(v==null){pen=false;continue}
      path+=(pen?'L':'M')+x(i)+' '+y(v)+' ';pen=true
      graph.append(svg('circle',{cx:x(i),cy:y(v),r:points.length>22?2.3:3,fill:color}))
    }
    if(path)graph.append(svg('path',{d:path,fill:'none',stroke:color,'stroke-width':2.4,'stroke-dasharray':idx?'6 4':'none'}))
  })
  const move=e=>{
    const px=e.clientX-graph.getBoundingClientRect().left
    const t=clamp(Math.round((px-left)/(right-left)*(points.length-1)),0,points.length-1)
    if(focusYear!==points[t].year){focusYear=points[t].year;showYear();address()}
  }
  graph.addEventListener('click',move)
  $('plot').replaceChildren(graph)
  marks.append(svg('line',{x1:0,x2:0,y1:top,y2:bottom,stroke:'#56718c','stroke-width':1.5}))
  marks.dataset.origin=x(0)
  marks.dataset.step=points.length===1?0:(right-left)/(points.length-1)
  marker()
}
function marker(){
  const mark=$('marker')
  if(mark)mark.setAttribute('transform','translate('+(Number(mark.dataset.origin)+(focusYear-s.start)*Number(mark.dataset.step))+' 0)')
}
function showYear(){
  const p=points[focusYear-s.start]
  $('cursor').value=focusYear;$('cursor-year').value=focusYear
  $('readout').textContent=period(focusYear)+' · '+stateName(s.state)+' '+exact(p.a)+' ('+percent(p.ap)+') · '+stateName(s.compare)+' '+exact(p.b)+' ('+percent(p.bp)+')'
  marker()
  $('season-title').textContent='Month by month in '+focusYear
  $('season-note').textContent='Choose a year on the chart or move its slider. '+(s.mode==='year'?'':'Only highlighted months count in the comparison. ')+'Amounts in CAD.'
  const rows=monthRows(data[s.product],s,focusYear)
  const max=Math.max(1,...rows.flatMap(r=>[r.a,r.b]))
  const header=el('div','')
  header.append(el('strong','Month'),el('strong',stateName(s.state)),el('strong',stateName(s.compare)))
  $('monthly').replaceChildren(header,...rows.map(r=>{
    const row=el('div','')
    if(r.selected)row.className='selected'
    row.append(el('span',r.name))
    for(const n of [r.a,r.b]){
      const item=el('span',cash(n))
      item.title=exact(n)
      const bar=el('i','');bar.style.width=100*n/max+'%';item.append(bar);row.append(item)
    }
    return row
  }))
}
function rankedRow(title,number,info,width,active,click){
  const row=el('button','')
  row.type='button'
  if(active)row.setAttribute('aria-current','true')
  row.append(el('strong',title),el('b',number),el('span',info))
  const track=el('i','')
  track.style.width=clamp(width,0,100)+'%'
  row.append(track)
  row.onclick=click
  return row
}
async function jump(key,value){
  await chosen({[key]:value},key)
  $('history').focus()
  $('history').scrollIntoView({block:'start'})
}
function drawRanks(){
  const partners=ranking(data[s.product],s)
  const products=breakdown(data,s)
  $('detail-title').textContent=isExport()?'Which states buy from '+place()+'?':'Which states supply '+place()+'?'
  $('rank-scope').textContent=period(s.end)+' · '+(isExport()?'Domestic exports':'Imports')+' · Current CAD. Select a state or product to redraw the history above.'
  $('market-heading').textContent=sections[s.product]
  const deltas=s.rank!=='value'
  const max=Math.max(1,...partners.map(r=>Math.abs(deltas?r.delta:r.last)))
  const entries=expanded?partners:partners.slice(0,7)
  $('state-list').replaceChildren(...entries.map(r=>{
    const value=deltas?movement(r.delta):cash(r.last)
    const info=deltas?cash(r.first)+' → '+cash(r.last):percent(r.share)+' of U.S. total · '+movement(r.delta)+' vs '+s.start
    return rankedRow(stateName(r.code),value,info,Math.abs(deltas?r.delta:r.last)/max*100,r.code===s.state,()=>jump('state',r.code))
  }))
  $('more').textContent=expanded?'Show first seven':'Show all '+partners.length+' partners'
  $('product-heading').textContent=route(s.state)
  $('product-scope').textContent='Shares use all goods on this route, including sections outside the current filter. Choose a section to compare both states.'
  const top=Math.max(1,...products.map(p=>p.value))
  $('goods-list').replaceChildren(...(allProducts?products:products.slice(0,7)).map(p=>
    rankedRow(p.label,cash(p.value),percent(p.share)+' of route',p.value/top*100,p.index===s.product,()=>jump('product',p.index))))
  $('all-goods').textContent=allProducts?'Show first seven':'Show all 21 sections'
}
function download(what){
  const output=[]
  const provenance=['12-10-0099-01',meta.released,meta.checked,s.province,isExport()?'Domestic exports':'Imports',meta.products[s.product]]
  const headings=['StatCan table','Release date','Last checked','Canadian geography','Direction','HS section']
  const goods=data[s.product]
  if(what==='months'){
    output.push([...headings,'Month',s.state+' CAD',s.compare+' CAD','All U.S. partners CAD'])
    for(const item of points)for(const r of monthRows(goods,s,item.year)){
      if(r.selected)output.push([...provenance,r.date,r.a,r.b,r.gross])
    }
  }else{
    output.push([...headings,'US partner',period(s.start)+' CAD',period(s.end)+' CAD','Change CAD','End share (%)'])
    for(const r of ranking(goods,s))output.push([...provenance,stateName(r.code),r.first,r.last,r.delta,r.share])
  }
  const a=el('a','')
  a.download=[s.province,s.flow,s.state,s.compare,s.start,s.end,what].join('-')+'.csv'
  a.href=URL.createObjectURL(new Blob(['\uFEFF',csv(output)],{type:'text/csv;charset=utf-8'}))
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
const restore=()=>set(Object.fromEntries(new URLSearchParams(location.hash.slice(1))))
async function init(){
  try{
    const r=await fetch('edition.json')
    if(!r.ok)throw Error('Edition unavailable')
    meta=await r.json()
    $('edition').textContent='Statistics Canada · '+meta.start+' to '+meta.end+' · Checked '+meta.checked
    const places=Object.entries(meta.areas)
    options('province',[...places.filter(([k])=>k!=='NTNU'),['NTNU','N.W.T. including Nunavut (historical)']])
    const names=Object.keys(meta.states).filter(k=>k!=='US'&&k!=='OT').map(k=>[k,stateName(k)]).sort((a,b)=>a[1].localeCompare(b[1]))
    names.push(['OT',meta.states.OT])
    options('state',names);options('compare',names)
    options('product',sections.map((label,i)=>[i,label]))
    options('month',months.map((label,i)=>[i+1,label]))
    await restore()
  }catch(e){showError(e)}
}
for(const button of document.querySelectorAll('.jump'))button.onclick=()=>{
  const target=$(button.dataset.target)
  target.focus()
  target.scrollIntoView({block:'start'})
}
for(const k of fields)$(k).onchange=()=>chosen({},k)
for(const key of Object.keys(demos))$(key).onclick=()=>set(demos[key])
$('reset').onclick=()=>set(defaults)
$('retry').onclick=()=>location.reload()
$('cursor').oninput=()=>{focusYear=Number($('cursor').value);showYear();address()}
$('reverse').onclick=()=>chosen({flow:isExport()?'imports':'exports'},'flow')
$('more').onclick=()=>{expanded=!expanded;drawRanks()}
$('all-goods').onclick=()=>{allProducts=!allProducts;drawRanks()}
$('download').onclick=()=>download('months')
$('markets-csv').onclick=()=>download('markets')
window.addEventListener('resize',drawChart)
window.addEventListener('hashchange',()=>{if(location.hash.includes('=')||!location.hash)restore()})
init()
