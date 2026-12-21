"""Build dated, linkable destination comparisons from the same trade cells as the explorer."""
from collections import Counter, defaultdict
from html import escape
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

BASE = 'https://coolcode.ca/exportneighbours/'
SOURCE = 'https://open.canada.ca/data/en/dataset/2909a648-5753-4924-878a-b069392d9cde'

def totals(months, records):
    result = Counter()
    for month in months:
        result.update(records.get(month, {}))
    return result

def page(stage, slug, title, description, body):
    directory = stage / 'markets' / slug
    directory.mkdir(parents=True, exist_ok=True)
    relative = 'markets/' + (slug + '/' if slug else '')
    document = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)} | Export Neighbours</title><meta name="description" content="{escape(description,quote=True)}"><link rel="canonical" href="{BASE}{relative}"><link rel="icon" type="image/svg+xml" href="{'../../' if slug else '../'}cargo.svg"><meta name="theme-color" content="#102946"><link rel="stylesheet" href="{'../../' if slug else '../'}style.css"></head><body><header><div class="frame"><a class="brand" href="/">CoolCode</a><h1>{escape(title)}</h1><p>{escape(description)}</p></div></header><main class="frame">{body}<p><a href="{SOURCE}">Statistics Canada customs trade data</a> · <a href="https://www.statcan.gc.ca/en/reference/licence">Statistics Canada Open Licence</a></p></main></body></html>'''
    (directory / 'index.html').write_text(document, encoding='utf-8')
    return BASE + relative

def market_slug(province, product):
    return province.lower() + '-' + product


def market_comparisons(meta, current):
    """Use only published combinations with positive totals in the same period."""
    by_product, by_place = defaultdict(list), defaultdict(list)
    for (province, product), values in current.items():
        by_product[product].append((province, sum(values.values())))
        by_place[province].append(product)

    products, places = meta['products'], meta['provinces']
    comparisons = {}
    for province, keys in by_place.items():
        # A combined group (e.g. softwood) must fit entirely inside its parent.
        groups = {products[k][1]: k for k in keys if products[k][1].isdigit()}
        broader, narrower = {}, defaultdict(list)
        for key in keys:
            if key == 'all':
                continue
            codes = products[key][1].split(',')
            parents = [prefix for prefix in groups if all(
                len(prefix) < len(code) and code.startswith(prefix) for code in codes)]
            parent = groups[max(parents, key=len)] if parents else 'all'
            if parent in keys:
                broader[key] = parent
                narrower[parent].append(key)

        def product_link(key):
            return f'<a href="../{market_slug(province, key)}/">{escape(products[key][0])}</a>'

        for key in keys:
            peers = sorted(by_product[key], key=lambda pair: (-pair[1], places[pair[0]]))
            items = ''.join(
                f'<li><a href="../{market_slug(other, key)}/">{escape(places[other])}</a>'
                f' · CAD ${amount:,}</li>' for other, amount in peers if other != province)
            aside = ''
            if items:
                aside = (f'<h2>Compare other provinces and territories</h2>'
                         f'<p>{escape(products[key][0])} · Domestic exports from January through {escape(meta["end"])}. '
                         'Choose another origin to see its destinations. Only positive totals are shown.</p>'
                         f'<ul class="market-links">{items}</ul>')
            if key in broader or narrower[key]:
                aside += f'<h2>Other products from {escape(places[province])}</h2>'
                if key in broader:
                    aside += f'<p>Broader group · {product_link(broader[key])}</p>'
                if narrower[key]:
                    children = sorted(narrower[key], key=lambda k: products[k][0])
                    aside += ('<p>These groups are included in the total above. Adding them to it would double count exports.</p>'
                              '<ul class="market-links">' + ''.join(f'<li>{product_link(k)}</li>' for k in children) + '</ul>')
            if aside:
                comparisons[province, key] = f'<section id="compare-markets">{aside}</section>'
    return comparisons


def publish_markets(stage, meta, records):
    last = meta['months'][-1]
    current_months = [m for m in meta['months'] if m[:4] == last[:4]]
    previous_months = [str(int(m[:4])-1)+m[4:] for m in current_months]
    comparable = all(m in meta['months'] for m in previous_months)
    urls, links = [BASE+'interprovincial/',BASE+'states/',BASE+'mirror/'], defaultdict(list)
    period = meta['end']
    published = {}
    for key, trade in sorted(records.items()):
        current = totals(current_months, trade)
        if sum(current.values()) > 0:
            published[key] = current
    comparisons = market_comparisons(meta, published)
    for (province, product), current in published.items():
        previous = totals(previous_months, records[province, product])
        total, prior = sum(current.values()), sum(previous.values())
        place, kind = meta['provinces'][province], meta['products'][product][0]
        slug = market_slug(province, product)
        title = f'{place} exports — {kind} by destination'
        top, top_value = current.most_common(1)[0]
        description = f'Through {period}, {meta["countries"][top]} received {top_value/total:.1%} of {place}’s year-to-date domestic exports in this grouping.'
        rows=[]
        for country, value in current.most_common(10):
            earlier = previous.get(country)
            change = f'{100*(value/total-earlier/prior):+.1f} pp' if comparable and earlier is not None and prior>0 else '—'
            rows.append(f'<tr><th scope="row">{escape(meta["countries"][country])}</th><td>${value:,}</td><td>{value/total:.1%}</td><td>{change}</td></tr>')
        query=urlencode({'province':province,'product':product,'mode':'ytd','month':last})
        related = comparisons.get((province, product), '')
        jump = ' · <a href="#compare-markets">Compare markets for this period</a>' if related else ''
        body = f'''<p>From January through {escape(period)}, published domestic exports in this grouping totalled <strong>CAD ${total:,}</strong>. The table ranks destinations by their share of this province or territory’s exports of this product.</p><p><a href="../../?{escape(query)}">Explore this selection, all destinations and other periods</a> · <a href="../">Choose another place or product</a>{jump}</p><section><h2>Leading destinations</h2><div style="overflow-x:auto"><table><thead><tr><th>Destination</th><th>Export value (CAD)</th><th>Share</th><th>Share change vs. same months last year</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></section><p>Share change is measured in percentage points. A dash means these records do not supply a comparable figure. Values are nominal Canadian dollars. The place is the province or territory of origin. Checked {escape(meta["retrieved"])}.</p>{related}'''
        urls.append(page(stage, slug, title, description, body))
        links[place].append((kind,slug))
    listing='<p><a href="../interprovincial/">Compare trade between Canadian provinces and territories</a> · <a href="../states/">Trade by U.S. state</a> · <a href="../mirror/">Services mirror</a></p>'+''.join('<section><h2>'+escape(place)+'</h2><ul>'+''.join(f'<li><a href="{slug}/">{escape(kind)}</a></li>' for kind,slug in sorted(items))+'</ul></section>' for place,items in sorted(links.items()))
    urls.append(page(stage,'','Where do Canadian exports go?',f'Choose a province or territory and product to see leading destinations through {period} and how their shares changed.',listing))
    root=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for url in sorted(urls): ET.SubElement(ET.SubElement(root,'url'),'loc').text=url
    ET.ElementTree(root).write(stage/'sitemap.xml',encoding='utf-8',xml_declaration=True)
