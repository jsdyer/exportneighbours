export function delta(a,b) {
  if(a==null || b==null)return {amount:null,percent:null};
  return {amount:b-a,percent:a>0?100*(b-a)/a:null};
}
export function select(data,choices) {
  const {mode,origin,dest,price,product,start,end}=choices;
  const routes=mode==='routes', years=routes?data.routeYears:data.years;
  const source=routes?data.pairs:data.totals;
  const key=place=>routes?[origin,place,product].join('-'):[place,price,product].join('-');
  function record(place){
    const values=source[key(place)]||{}, a=values[start]??null,b=values[end]??null;
    return {place,values,a,b,...delta(a,b)};
  }
  const selected=record(routes?dest:origin);
  const ranking=Object.keys(data.places).filter(p=>p!=='CA'&&(!routes||p!==origin))
    .map(record).sort((a,b)=>(b.b??-1)-(a.b??-1)||a.place.localeCompare(b.place));
  return {selected,ranking,years:years.map(y=>[y,selected.values[y]??null])};
}
