import {tradeShift,shiftYears,csv} from './model.mjs?v=trade4';

const id=k=>document.getElementById(k);
const value=n=>'$'+Math.abs(n).toLocaleString('en-CA');
const delta=n=>(n>0?'+':n<0?'−':'')+value(n);
const short=n=>new Intl.NumberFormat('en-CA',{notation:'compact',maximumFractionDigits:2,style:'currency',currency:'CAD',currencyDisplay:'narrowSymbol'}).format(n);
const signed=n=>(n>0?'+':n<0?'−':'')+short(Math.abs(n));
function el(tag,txt,cls){
  const x=document.createElement(tag);
  if(txt!=null)x.textContent=txt;
  if(cls)x.className=cls;
  return x;
}
function summary(s) {
  if (s.america<0) {
    if(s.other<0)return 'Both markets fell. Sales elsewhere amplified the U.S. decline.';
    if(!s.other)return 'Other markets held steady as sales to the U.S. fell.';
    const fraction=s.offset<0.1?'less than 0.1%':s.offset.toLocaleString('en-CA',{maximumFractionDigits:1})+'%';
    return 'Gains outside the U.S. covered '+fraction+' of the U.S. decline.';
  }
  if(!s.america)return 'U.S. sales held steady. The net change came from other markets.';
  if(s.other<0)return 'U.S. sales rose while the rest of the world bought less by value.';
  return s.other?'Sales rose in both markets.':'Sales rose in the U.S. and held steady elsewhere.';
}
export function drawShift({data,periods,edition,range,chooseDestination,writeLink}){
  const start=id('shift-year'),mode=id('mode').value,end=periods.selected.at(-1);
  const choices=shiftYears(end,mode,edition.months);
  const saved=start.value || new URLSearchParams(location.search).get('baseline');
  start.replaceChildren(...choices.map(y=>new Option(y,y)));
  if(choices.includes(saved))start.value=saved;
  start.disabled=!choices.length;
  const good=id('product').value,place=id('province').value;
  const title=edition.provinces[place]+' · '+edition.products[good][0];
  function render(){
    const s=tradeShift(data,periods.selected,start.value);
    id('shift-name').textContent=title+' · '+range(periods.selected);
    id('shift-details').hidden=!s;
    id('shift-lead').textContent=s?summary(s):choices.length?
      'Choose a pair with positive recorded exports in both periods.':
      'Choose a later period for a comparison with the same months.';
    if(!s)return;
    id('shift-note').textContent='Outside the U.S., the share went from '+s.oldShare.toFixed(1)+'% to '+s.share.toFixed(1)+'%.'+
      (s.other<0&&s.share>s.oldShare?' That larger share hides a drop in dollars.':'')+
      ' All values are nominal CAD. Prices, exchange rates and volumes can change them.';
    id('shift-when').textContent=range(s.prior)+' → '+range(periods.selected);
    const max=Math.max(1,...s.groups.map(g=>Math.abs(g.delta)));
    id('shift-bars').replaceChildren(...s.groups.map(g=>{
      const row=el('div',null,'s-row');
      const rail=el('div',null,'s-rail');
      const bar=el('i',null,g.delta<0?'fall':'rise');
      bar.style.width=50*Math.abs(g.delta)/max+'%';
      rail.append(bar);
      row.append(el('span',g.label),rail,el('strong',signed(g.delta)));
      row.title=g.label+' · '+delta(g.delta);
      return row;
    }));
    const list=id('shift-markets');
    list.replaceChildren(...s.partners.slice(0,4).map(r=>{
      const b=el('button',edition.countries[r.code]+' '+signed(r.delta));
      b.title='Show monthly shares · '+delta(r.delta); b.type='button';
      b.onclick=()=>chooseDestination(r.code);return b;
    }));
    id('shift-movers').hidden=!s.partners.length;
    id('shift-values').replaceChildren(...s.groups.map(g=>{
      const tr=el('tr');
      tr.append(el('th',g.label),el('td',value(g.before)),el('td',value(g.now)),el('td',delta(g.delta)));return tr;
    }));
    id('shift-save').onclick=()=>{
      const out=[['origin','product','hs','start','end','prior_start','prior_end','market','prior_cad','current_cad','difference_cad','retrieved']];
      for(const row of s.groups)out.push([place,edition.products[good][0],edition.products[good][1],periods.selected[0],end,s.prior[0],s.prior.at(-1),row.label,row.before,row.now,row.delta,edition.retrieved]);
      const a=el('a');a.href=URL.createObjectURL(new Blob([csv(out)],{type:'text/csv;charset=utf-8'}));
      a.download=['shift',place,good,end,mode,start.value].join('-')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1200);
    };
  }
  start.onchange=()=>{render();writeLink();};
  render();
}
