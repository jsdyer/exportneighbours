// Compact monthly vectors follow the dimension order in the StatCan cube.
export const sections=[
  'All merchandise','I · Animals & animal products','II · Vegetable products','III · Fats & oils',
  'IV · Prepared foods, drinks & tobacco','V · Mineral products','VI · Chemical products',
  'VII · Plastics & rubber','VIII · Hides & leather','IX · Wood & cork products',
  'X · Pulp & paper','XI · Textiles','XII · Footwear & headgear','XIII · Stone, ceramics & glass',
  'XIV · Precious metals, stones & coin','XV · Base metals','XVI · Machinery & electrical equipment',
  'XVII · Transport equipment','XVIII · Precision instruments & clocks','XIX · Arms & ammunition',
  'XX · Other manufactured goods','XXI · Art & antiques'
]
export const months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
export const baseYear=1990
export const stamp=t=>(baseYear+Math.floor(t/12))+'-'+String(t%12+1).padStart(2,'0')
export const clamp=(n,start,end)=>Math.max(start,Math.min(end,n))
export function dates(coverage, mode, chosen){
  const first=mode==='month'?chosen-1:0
  const last=mode==='year'?11:chosen-1
  const min=baseYear+Math.ceil((coverage.first-first)/12)
  const max=baseYear+Math.floor((coverage.last-last)/12)
  const label=mode==='month'?months[last]:last===11?'Full year':last===0?'Jan':'Jan–'+months[last]
  return {first,last,min,max,label}
}
export function total(vector,year,range){
  let amount=0
  for(let month=range.first;month<=range.last;++month){
    const cell=vector[(year-baseYear)*12+month]
    if(!Number.isFinite(cell))return null
    amount+=cell
  }
  return amount*1000
}
export const share=(n,den)=>n!=null&&den>0?n/den*100:null
export const change=(a,b)=>a!=null&&b!=null?b-a:null

export function matrix(data,meta){
  const codes=Object.keys(meta.states)
  if(data.length!==sections.length*codes.length||data.some(v=>v.length!==meta.months))
    throw Error('Incomplete trade series')
  return sections.map((_,i)=>Object.fromEntries(codes.map((c,j)=>[c,data[i*codes.length+j]])))
}
export function series(goods,s){
  const points=[]
  for(let year=s.start;year<=s.end;year++){
    const gross=total(goods.US,year,s.range)
    const a=total(goods[s.state],year,s.range),b=total(goods[s.compare],year,s.range)
    points.push({year,gross,a,b,ap:share(a,gross),bp:share(b,gross)})
  }
  return points
}
export function ranking(goods,s){
  const gross=total(goods.US,s.end,s.range)
  const rows=Object.keys(goods).filter(k=>k!=='US').map(code=>{
    const a=total(goods[code],s.start,s.range),b=total(goods[code],s.end,s.range)
    return {code,first:a,last:b,delta:change(a,b),share:share(b,gross)}
  })
  const key=s.rank==='value'?'last':'delta'
  rows.sort((a,b)=>a[key]==null?b[key]==null?0:1:b[key]==null?-1:
    (s.rank==='fall'?1:-1)*(a[key]-b[key])||a.code.localeCompare(b.code))
  return rows
}
export function breakdown(data,s){
  const gross=total(data[0][s.state],s.end,s.range)
  return sections.slice(1).map((label,index)=>{
    const value=total(data[index+1][s.state],s.end,s.range)
    return {label,index:index+1,value,share:share(value,gross)}
  }).sort((a,b)=>(b.value??-Infinity)-(a.value??-Infinity))
}
export function monthRows(goods,s,year){
  return months.map((name,i)=>{
    const t=(year-baseYear)*12+i
    const vals=[s.state,s.compare,'US'].map(code=>Number.isFinite(goods[code][t])?goods[code][t]*1000:null)
    return {name,date:stamp(t),selected:i>=s.range.first&&i<=s.range.last,a:vals[0],b:vals[1],gross:vals[2]}
  })
}
export function csv(rows){
  return rows.map(line=>line.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n')
}
