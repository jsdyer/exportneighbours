import assert from 'node:assert/strict'
import { test } from 'node:test'
import { asCSV, healthMessage, series } from '../web/mirror/model.mjs'

const data = {
  source: 'batis', checkedAt: '2026-12-19T00:00:00Z',
  rows: [['USA', 'SD', 2024, 12473, 11774], ['USA', 'SD', 2022, 0, 3],
    ['USA', 'SC', 2024, 7545.9, 8140], ['GBR', 'SD', 2023, 20, 20]]
}
test('Only matched reports appear, preserving import-minus-export direction and base', () => {
  const rows = series(data, 'USA', 'SD')
  assert.deepEqual(rows.map(r => r.year), [2024, 2022])
  assert.equal(rows[0].gap, -699)
  assert.equal(rows[0].percent, -699 / 12473 * 100)
  assert.equal(rows[1].percent, null)
  assert.equal(series(data, 'GBR', 'SD')[0].gap, 0)
})
test('CSV carries the publication, units, keys and signed gap', () => {
  const csv = asCSV(data, 'USA', 'SC')
  assert.match(csv, /USD millions/)
  assert.match(csv, /OECD–WTO BaTIS,2026-12-19T00:00:00Z,USA,SC,2024,7545.9,8140,594.1/)
  assert.equal(csv.trim().split('\n').length, 2)
})
test('Visitor notices distinguish a provider outage from refused access', () => {
  const failure = { checkedAt: data.checkedAt, key: 'WTO_API_KEY', status: 'upstream', httpStatus: 500 }
  assert.match(healthMessage(failure), /unavailable.*HTTP 500/)
  assert.match(healthMessage({...failure, status:'rejected', httpStatus:403, lastSuccessAt:data.checkedAt}), /refused.*retained/)
  assert.match(healthMessage(null), /could not be read/)
})
test('WTO diagnostic identifies the failed part separately from the usable edition', () => {
  const failure = { checkedAt: data.checkedAt, key: 'WTO_API_KEY', status: 'upstream', httpStatus: 500,
    flow:'X',stage:'request',sector:'SC' }
  assert.match(healthMessage(failure), /Canadian exports request failed for transport.*OECD/)
  assert.doesNotMatch(healthMessage({...failure, stage:'secret error'}), /secret/)
})
test('Historical comparisons carry the final year into notices and CSV', () => {
  const edition = {...data, source:'wto', historical:true}
  const notice = healthMessage({checkedAt: data.checkedAt, key:'WTO_API_KEY', status:'ok',
    coverage:{historical:true, latestYear:2024, matched:4, missing:['MEX-SC']}})
  assert.match(notice, /through 2024.*Mexico.*transport/)
  assert.match(asCSV(edition, 'USA', 'SC'), /WTO Statistics · historical through 2024/)
  assert.deepEqual(series(edition, 'MEX', 'SC'), [])
})
