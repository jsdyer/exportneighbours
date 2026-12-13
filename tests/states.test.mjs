import {test} from 'node:test'
import assert from 'node:assert/strict'
import {breakdown,change,csv,dates,matrix,monthRows,ranking,series,share,stamp,total} from '../web/states/model.mjs'
const coverage={first:0,last:21}
const range=dates(coverage,'ytd',10)
const goods={US:Array(22).fill(10),MI:Array(22).fill(2),OH:[...Array(12).fill(3),...Array(10).fill(1)],OT:Array(22).fill(null)}
const s={range,state:'MI',compare:'OH',start:1990,end:1991,rank:'value'}
test('Aligns months, including first and last partial years, and converts thousands exactly once',()=>{
  assert.equal(stamp(441),'2026-10')
  assert.equal(dates(coverage,'year',10).max,1990)
  assert.equal(dates({first:4,last:36},'month',3).min,1991)
  assert.equal(dates({first:4,last:36},'month',5).min,1990)
  assert.deepEqual(series(goods,s),[
    {year:1990,a:20000,b:30000,gross:100000,ap:20,bp:30},
    {year:1991,a:20000,b:10000,gross:100000,ap:20,bp:10}
  ])
  assert.equal(monthRows(goods,s,1991)[10].a,null)
  assert.equal(monthRows(goods,s,1991)[9].selected,true)
  assert.equal(total(goods.OH,1991,dates(coverage,'month',9)),1000)
})
test('No zero-filling missing observations or inventing changes and shares',()=>{
  assert.equal(total([1,null,0],1990,{first:0,last:2}),null)
  assert.equal(total([0,0],1990,{first:0,last:1}),0)
  assert.equal(change(null,200),null)
  assert.equal(share(0,0),null)
  assert.equal(share(null,1),null)
  assert.equal(ranking(goods,{...s,rank:'fall'})[0].code,'OH')
  const r=ranking(goods,s)
  assert.deepEqual(r.map(x=>x.code),['MI','OH','OT'])
  assert.equal(r[1].delta,-20000);assert.equal(r[0].share,20)
  assert.ok(csv([[null,0]]).includes('"","0"'))
})
test('Goods totals use the published all-goods figure, never a sum of rounded categories',()=>{
  const data=Array.from({length:22},(_,i)=>({MI:Array(22).fill(i===0?50:1)}))
  assert.equal(breakdown(data,s)[0].share,2)
  assert.throws(()=>matrix([],{states:{US:'United States'},months:22}))
})
