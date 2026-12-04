"""Annual interprovincial exports. Keep economic accounts and bilateral flows separate."""
import csv
from datetime import date
import gzip
import io
import json
import math
from pathlib import Path
import zipfile

TABLES = ('36100222', '12100088')
PLACES = dict(CA='Canada', NL='Newfoundland and Labrador', PE='Prince Edward Island',
              NS='Nova Scotia', NB='New Brunswick', QC='Quebec', ON='Ontario', MB='Manitoba',
              SK='Saskatchewan', AB='Alberta', BC='British Columbia', YT='Yukon',
              NT='Northwest Territories', NU='Nunavut')
CODES = {v:k for k,v in PLACES.items()}
MEASURES = {'Exports to other provinces':'1', 'Exports of goods to other provinces':'2',
            'Exports of services to other provinces':'3'}
PRICES = {'Current prices':'current','Chained (2017) dollars':'real'}


def rows(path, table):
    with zipfile.ZipFile(path) as archive, archive.open(table+'.csv') as raw:
        yield from csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig'))


def put(series, key, row):
    if row['UOM'] != 'Dollars' or row['SCALAR_FACTOR'] != 'millions':
        raise ValueError(f'Unexpected units for {key}')
    year = int(row['REF_DATE'])
    value = float(row['VALUE']) if row['VALUE'] and row['STATUS'] not in ('x','F','..','...') else None
    item = series.setdefault(key, {})
    if year in item or (value is not None and (not math.isfinite(value) or value < 0)):
        raise ValueError(f'Check {key} {year}')
    item[year] = value


def extract(accounts, routes):
    totals, pairs, products = {}, {}, {}
    for r in accounts:
        area,price,product = CODES.get(r['GEO']), PRICES.get(r['Prices']), MEASURES.get(r['Estimates'])
        if area and price and product and int(r['REF_DATE']) >= 1999 and not (area=='CA' and price=='real'):
            put(totals, f'{area}-{price}-{product}', r)
    for r in routes:
        origin = CODES.get(r['GEO'])
        flow = r['Trade flow detail']
        dest = CODES.get(flow[3:]) if flow.startswith('To ') else None
        if not origin or not dest or 'CA' in (origin,dest) or dest==origin:
            continue
        product = str(int(r['COORDINATE'].split('.')[-1]))
        if products.setdefault(product,r['Product']) != r['Product']:
            raise ValueError(f'Check product {product}')
        put(pairs, f'{origin}-{dest}-{product}', r)
    if [products.get(str(i)) for i in (1,2,3)] != ['Total products','Total goods','Total services'] or len(products)<50:
        raise ValueError('Review the route product list')
    def span(series, start, minimum):
        years = sorted({y for values in series.values() for y in values})
        if not years or years[-1]<minimum or years!=list(range(start,years[-1]+1)):
            raise ValueError('Incomplete interprovincial period')
        return years
    years, route_years = span(totals,1999,2025), span(pairs,2007,2023)
    def check(series, key, period):
        if any(series.get(key,{}).get(y) is None for y in period):
            raise ValueError(f'Missing published total for {key}')
    for area in PLACES:
        for product in MEASURES.values():
            check(totals, f'{area}-current-{product}', years)
            if area!='CA':
                check(totals, f'{area}-real-{product}', years)
        if area!='CA':
            for dest in PLACES.keys()-{'CA',area}:
                check(pairs, f'{area}-{dest}-1', route_years)
    return dict(retrieved=date.today().isoformat(), places=PLACES, products=products, years=years,
                routeYears=route_years, latest=years[-1], routeLatest=route_years[-1], totals=totals, pairs=pairs)


def collect(folder, cache, download):
    paths = []
    for table in TABLES:
        path = (cache or folder) / (table+'.zip')
        if not path.exists():
            download(f'https://www150.statcan.gc.ca/n1/tbl/csv/{table}-eng.zip', path)
        paths.append(path)
    result = extract(*(rows(path,table) for path,table in zip(paths,TABLES)))
    prior = folder.parent / 'interprovincial.json.gz'
    if prior.exists():
        previous = json.loads(gzip.decompress(prior.read_bytes()))
        if any(result[k] < previous[k] for k in ('latest','routeLatest')):
            raise ValueError('Refusing shorter interprovincial coverage')
    (folder/prior.name).write_bytes(gzip.compress(encode(result),mtime=0))
    print(f"Provincial totals through {result['latest']}, routes through {result['routeLatest']}",flush=True)


def encode(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()


def publish(data, stage):
    result = json.loads(gzip.decompress((data/'interprovincial.json.gz').read_bytes()))
    pairs = result.pop('pairs')
    target = stage/'interprovincial'
    for origin in PLACES.keys()-{'CA'}:
        (target/(origin+'.json')).write_bytes(encode({k:v for k,v in pairs.items() if k.startswith(origin+'-')}))
    (target/'annual.json').write_bytes(encode(result))
    year = result['latest']
    values = result['totals']['CA-current-1']
    now, prior = values[str(year)], values[str(year-1)]
    summary = (f'Canadian interprovincial exports of goods and services totalled ${now/1000:,.3f} billion in {year}, '
               f'compared with ${prior/1000:,.3f} billion in {year-1} ({now/prior-1:+.1%} in current dollars).')
    page = target/'index.html'
    page.write_text(page.read_text().replace('{{SUMMARY}}',summary).replace('{{LATEST}}',str(year))
                    .replace('{{ROUTES}}',str(result['routeLatest'])).replace('{{CHECKED}}',result['retrieved']))
