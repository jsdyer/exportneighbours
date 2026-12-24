export const partners = new Map([
  ['USA', 'United States'], ['AUS', 'Australia'], ['FRA', 'France'], ['ITA', 'Italy'],
  ['JPN', 'Japan'], ['MEX', 'Mexico'], ['NLD', 'Netherlands'], ['GBR', 'United Kingdom']
])
export const services = new Map([['SD', 'Travel'], ['SC', 'Transport']])
export const titles = new Map([['batis', 'OECD–WTO BaTIS'], ['wto', 'WTO Statistics']])

export function editionTitle(edition) {
  const name = titles.get(edition.source)
  return edition.historical ? name + ' · historical through ' + Math.max(...edition.rows.map(r => r[2])) : name
}

export function series(edition, partner, sector) {
  return edition.rows
    .filter(([p, s]) => partner === p && sector === s)
    .map(([, , year, exports, imports]) => ({
      year, exports, imports, gap: imports - exports,
      percent: exports === 0 ? null : (imports - exports) / exports * 100
    })).sort((a, b) => b.year - a.year)
}

export function asCSV(edition, partner, sector) {
  const header = 'Source,Retrieved UTC,Partner,Service,Year,Canada exports USD millions,Partner imports USD millions,Imports minus exports USD millions'
  const rows = series(edition, partner, sector).map(r =>
    [editionTitle(edition), edition.checkedAt, partner, sector, r.year,
      r.exports, r.imports, Number(r.gap.toFixed(6))].join(','))
  return [header, ...rows].join('\r\n') + '\r\n'
}

export function healthMessage(row) {
  const errors = {
    upstream: 'The WTO API was unavailable', rejected: 'The WTO API refused access',
    missing: 'The WTO connection is unconfigured', quota: 'The WTO API request limit was reached',
    invalid: 'The WTO data did not pass validation'
  }
  if (!row || !row.checkedAt || row.key !== 'WTO_API_KEY') return 'The WTO check could not be read.'
  const day = row.checkedAt.slice(0, 10)
  if (row.status === 'ok' && row.coverage?.historical) {
    const coverage = row.coverage
    return 'WTO API checked ' + day + '. The separate WTO series has ' + coverage.matched +
      ' matched annual pairs through ' + coverage.latestYear + '.' +
      (coverage.missing.includes('MEX-SC') ? ' Mexico has no matched transport reports in that edition.' : '') +
      ' Use OECD–WTO BaTIS for broader coverage.'
  }
  if (row.status === 'ok') return 'WTO API checked ' + day + '.'
  const flow = {X: 'Canadian exports', M: 'partner imports'}[row.flow]
  const stage = {request: 'request', validation: 'response validation'}[row.stage]
  const problem = stage && flow ? ' The ' + flow + ' ' + stage + ' failed' +
    (services.has(row.sector) ? ' for ' + services.get(row.sector).toLowerCase() : '') + '.' : ''
  const code = row.httpStatus ? ' (HTTP ' + row.httpStatus + ')' : ''
  return (errors[row.status] || 'The WTO check is incomplete') + code + ' on ' + day + '.' + problem + ' ' +
    (row.lastSuccessAt ? 'The previous WTO edition is retained.' : 'Showing the joint OECD–WTO edition retrieved from OECD.')
}
