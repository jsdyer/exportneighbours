import test from 'node:test';
import assert from 'node:assert/strict';
import {monthsFor,compare,csv} from '../web/model.mjs';
const dates=['202301','202302','202401','202402','202403'];
test('compares matching months for year-to-date and no partial prior period',()=>{
  assert.deepEqual(monthsFor('202402','ytd',dates),{selected:['202401','202402'],previous:['202301','202302']});
  assert.deepEqual(monthsFor('202403','ytd',dates).previous,[]);
  assert.deepEqual(monthsFor('202402','month',dates),{selected:['202402'],previous:['202302']});
});
test('new and departed partners use all destinations in each period',()=>{
  const r=compare({'202301':{US:25,JP:75},'202401':{US:50,CN:50}},{selected:['202401'],previous:['202301']});
  assert.equal(r.rows.find(x=>x.code==='US').change,25);
  assert.equal(r.rows.find(x=>x.code==='JP').change,-75);
  assert.equal(r.rows.find(x=>x.code==='CN').change,50);
});
test('no reported total or prior data yields unavailable shares',()=>{
  assert.equal(compare({'202301':{US:10}},{selected:['202401'],previous:['202301']}).rows[0].share,null);
  assert.equal(compare({'202401':{US:10}},{selected:['202401'],previous:[]}).rows[0].change,null);
});
test('CSV quotes commas, quotes and missing fields',()=>{
  assert.equal(csv([['A, B','"C"',null]]),'"A, B","""C""",""\r\n');
});

import {productOptions} from '../web/model.mjs';
import {delta,select} from '../web/interprovincial/series.mjs';
test('product search supports words, alternate spelling and codes',()=>{
  const items={metal:['Aluminum articles','76'],car:['Electric cars','870380']};
  assert.equal(productOptions(items,'aluminium')[0][0],'metal');
  assert.equal(productOptions(items,'HS8703 cars')[0][0],'car');
  assert.equal(productOptions(items,'lobster').length,0);
});
test('published zeros and missing pairs remain distinct and units stay separate',()=>{
  const data={places:{CA:'Canada',BC:'BC',AB:'AB',NS:'NS'},years:[2024,2025],routeYears:[2022,2023],
    pairs:{'BC-AB-1':{2023:0},'BC-NS-1':{2022:30,2023:20}},totals:{'BC-real-1':{2024:50,2025:60}}};
  const choice={mode:'routes',origin:'BC',dest:'AB',product:'1',price:'real',start:2022,end:2023};
  const result=select(data,choice);
  assert.deepEqual(result.years,[[2022,null],[2023,0]]);
  assert.deepEqual(result.ranking.map(r=>r.place),['NS','AB']);
  assert.equal(result.selected.amount,null);
  assert.deepEqual(delta(0,9),{amount:9,percent:null});
  assert.equal(select(data,{...choice,mode:'totals',start:2024,end:2025}).selected.percent,20);
});

import {tradeShift,shiftYears} from '../web/model.mjs';
test('offset uses dollar changes including small destinations and losses',()=>{
  const data={'202301':{US:500,GB:20,CL:40},'202601':{US:400,GB:100,FR:15}};
  const s=tradeShift(data,['202601'],'2023');
  assert.deepEqual([s.america,s.other,s.net,s.offset],[-100,55,-45,55]);
  assert.deepEqual(s.partners.map(r=>r.delta),[80,-40,15]);
  assert.equal(s.groups[0].delta+s.groups[1].delta,s.groups[2].delta);
});
test('a share gain can hide falling sales to the rest of the world',()=>{
  const s=tradeShift({'202401':{US:200,MX:90},'202501':{US:100,MX:80}},['202501'],'2024');
  assert.ok(s.share>s.oldShare);assert.equal(s.other,-10);assert.equal(s.offset,0);
});
test('falling US only, more than complete offset, missing years and zeroes',()=>{
  const a={'202301':{US:50},'202401':{US:60},'202501':{US:50,IT:25},'202601':{JP:0}};
  assert.equal(tradeShift(a,['202401'],'2023').offset,null);
  assert.equal(tradeShift(a,['202501'],'2024').offset,250);
  assert.equal(tradeShift(a,['202601'],'2025'),null);
  assert.equal(tradeShift(a,['202501'],'2025'),null);
  assert.deepEqual(shiftYears('202402','ytd',['202302','202401','202402']),[]);
  assert.deepEqual(shiftYears('202402','month',['202302','202401','202402']),['2023']);
});
