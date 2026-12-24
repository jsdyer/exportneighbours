import { partners, services, editionTitle, series, asCSV, healthMessage } from './model.mjs'

const el = id => document.getElementById(id)
const put = (id, value) => { el(id).textContent = value }
const number = (value, signed = false) => value.toLocaleString('en-CA', {
  maximumFractionDigits: 2, signDisplay: signed ? 'exceptZero' : 'auto'
})
const money = (value, signed) => number(value, signed) + ' million USD'
const editions = new Map()
const selected = () => editions.get(el('source').value)
const makeNode = (tag, text = '') => {
  const node = document.createElement(tag)
  node.textContent = text
  return node
}

function drawChart(rows, current) {
  const chart = el('chart')
  const body = document.querySelector('#history tbody')
  chart.replaceChildren()
  body.replaceChildren()
  const max = Math.max(1, ...rows.flatMap(r => [r.exports, r.imports]))
  for (let year = rows[0].year; year >= rows.at(-1).year; year--) {
    const row = rows.find(r => r.year === year)
    const line = makeNode(row ? 'button' : 'div')
    line.append(makeNode('span', year))
    chart.append(line)
    if (!row) {
      line.append(makeNode('span', 'No matched reports'))
      continue
    }
    const label = year + ' · Canada ' + number(row.exports) + ' · Partner ' + number(row.imports) + ' (US$ millions)'
    line.setAttribute('aria-label', label)
    line.title = label
    line.setAttribute('aria-pressed', String(year === current))
    line.addEventListener('click', () => {
      render(year)
      el('year').focus()
    })
    const tracks = makeNode('span')
    tracks.className = 'tracks'
    for (const value of [row.exports, row.imports]) {
      const bar = makeNode('i')
      bar.style.width = (100 * value / max) + '%'
      tracks.append(bar)
    }
    line.append(tracks)
    const tr = makeNode('tr')
    if (year === current) tr.className = 'active'
    tr.append(makeNode('th', year), makeNode('td', number(row.exports)),
      makeNode('td', number(row.imports)), makeNode('td', number(row.gap, true)))
    body.append(tr)
  }
}

function render(requestedYear) {
  const data = selected()
  const partner = el('partner').value
  const sector = el('service').value
  const rows = series(data, partner, sector)
  const hash = new URLSearchParams({partner, service: sector, source: data.source})
  el('year').disabled = !rows.length
  el('results').hidden = el('series').hidden = !rows.length
  el('no-pairs').hidden = Boolean(rows.length)
  if (!rows.length) {
    el('year').replaceChildren(new Option('Unavailable', ''))
    put('no-pairs', editionTitle(data) + ' has no matching ' + services.get(sector).toLowerCase() +
      ' reports for ' + partners.get(partner) + '. Change source or select a different service.')
    history.replaceState(null, '', '#' + hash)
    el('share').href = location.href
    return
  }
  const row = rows.find(r => r.year === requestedYear) || rows[0]
  el('year').replaceChildren(...rows.map(r => new Option(r.year, r.year)))
  el('year').value = row.year
  put('title', services.get(sector) + ' · Canada → ' + partners.get(partner) + ' · ' + row.year)
  put('definition', sector === 'SD'
    ? 'Travel covers purchases in Canada by visitors from the partner economy, including accommodation, food and study expenses.'
    : 'Transport covers passenger and freight services and related support supplied by Canadian residents to residents of the partner economy.')
  put('exports', money(row.exports))
  put('imports', money(row.imports))
  put('gap', money(row.gap, true))
  put('explanation', row.gap === 0 ? 'Both reports agree.' :
    'Partner imports were ' + (row.percent === null ? number(Math.abs(row.gap)) + ' million' :
      number(Math.abs(row.percent)) + '%') + (row.gap > 0 ? ' higher' : ' lower') + ' than Canadian exports.')
  put('source-note', 'Current US dollars · ' + editionTitle(data) + ' · Retrieved ' +
    data.checkedAt.slice(0, 10) + ' · ' + rows.length + ' matched years')
  drawChart(rows, row.year)
  hash.set('year', row.year)
  history.replaceState(null, '', '#' + hash)
  el('share').href = location.href
}

async function read(path) {
  const response = await fetch(path, {cache: 'no-cache'})
  if (!response.ok) throw new Error('Unavailable edition')
  return response.json()
}

async function load() {
  const [data, receipt] = await Promise.all([
    read('./edition.json'), read('../api-health.json').catch(() => [])
  ])
  editions.set('batis', data)
  const status = receipt[0]
  put('wto-status', healthMessage(status))
  if (status?.status !== 'ok') el('wto-status').className = 'warning'
  if (status?.lastSuccessAt) {
    const extra = await read('./wto.json').catch(() => null)
    if (extra?.checkedAt === status.lastSuccessAt && extra.source === 'wto') {
      editions.set('wto', extra)
    } else {
      el('wto-status').className = 'warning'
      put('wto-status', 'The matching WTO edition is unavailable. Showing OECD–WTO data only.')
    }
  }
  for (const [key, name] of partners) el('partner').add(new Option(name, key))
  for (const key of editions.keys()) el('source').add(new Option(editionTitle(editions.get(key)), key))
  el('edition-control').hidden = editions.size < 2
  const hash = new URLSearchParams(location.hash.slice(1))
  for (const [id, choices] of [['partner', partners], ['service', services], ['source', editions]]) {
    if (choices.has(hash.get(id))) el(id).value = hash.get(id)
    el(id).addEventListener('change', () => render(Number(el('year').value)))
  }
  if (hash.get('source') === 'wto' && !editions.has('wto')) {
    el('wto-status').append(' The requested WTO edition could not be loaded. Showing OECD–WTO data instead.')
  }
  el('year').addEventListener('change', () => render(Number(el('year').value)))
  el('download').addEventListener('click', () => {
    const partner = el('partner').value
    const service = el('service').value
    const data = selected()
    const csv = asCSV(data, partner, service)
    const link = document.createElement('a')
    link.download = [data.source, 'CAN', partner, service].join('-') + '.csv'
    link.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv'}))
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  })
  render(Number(hash.get('year')))
  el('loading').hidden = true
  el('compare').hidden = false
}

load().catch(() => {
  put('loading', 'The published comparison could not be loaded. Please reload or use the source links below.')
  put('wto-status', 'The comparison is unavailable.')
})
