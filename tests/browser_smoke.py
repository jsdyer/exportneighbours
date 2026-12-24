"""Exercise the built starter at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import json
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_trade(page, base, screenshots=None):
    page.goto(base)
    page.locator('#ranking tr').first.wait_for()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    destination=page.locator('#ranking .market').nth(1)
    destination.click()
    assert page.input_value('#destination') == destination.get_attribute('data-code')
    assert destination.get_attribute('aria-current') == 'true'
    assert page.evaluate("document.activeElement.id") == 'history'
    assert page.locator('.share-track').count()
    assert page.locator('#product option').count() >= 125
    page.fill('#find','maple syrup')
    page.wait_for_function("document.querySelector('#definition').textContent.includes('170220')")
    assert page.input_value('#product') == 'hs170220'
    page.fill('#find','no-such-product')
    assert page.locator('#result').is_hidden()
    page.click('[data-place="ON"]')
    page.wait_for_function("document.querySelector('#definition').textContent.includes('8703')")
    page.locator('#destination option').first.wait_for(state='attached')
    page.select_option('#destination',index=0)
    selected=page.input_value('#destination')
    page.reload()
    page.locator('#ranking tr').first.wait_for()
    assert page.input_value('#destination') == selected
    page.goto(base+'?province=ON&product=hs8703&mode=ytd&month=202610#shift')
    page.wait_for_selector('#shift-bars .s-row')
    assert page.locator('#shift-bars .s-row').count()==3
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.select_option('#shift-year','2023')
    assert '2023' in page.inner_text('#shift-when')
    assert 'baseline=2023' in page.get_attribute('#shift-link','href')
    page.reload()
    page.wait_for_selector('#shift-bars .s-row')
    assert page.input_value('#shift-year')=='2023'
    if screenshots:
        page.locator('#shift').screenshot(path=str(screenshots/f'shift-{page.viewport_size["width"]}.png'))
    with page.expect_download() as result:
        page.click('#shift-save')
    assert 'difference_cad' in result.value.path().read_text()
    page.locator('#shift-markets button').first.click()
    assert page.input_value('#destination')!='US'
    page.select_option('#month','202301')
    page.wait_for_selector('#shift-details',state='hidden')
    assert page.locator('#shift-year').is_disabled()
    page.click('a[href="./interprovincial/"]')
    page.wait_for_selector('#heading')
    assert page.locator('#ranking tr').count()==13
    assert page.locator('#price option').count()==1
    page.click('#breadth summary')
    assert page.locator('#breadth li a').count()==10
    page.click('#ns')
    assert page.locator('#breadth').is_hidden()
    assert page.input_value('#price')=='real'
    page.click('#bc')
    page.wait_for_selector('#heading')
    assert page.inner_text('#heading')=='British Columbia → Alberta'
    assert page.locator('#ranking tr').count()==12
    assert page.locator('#product option').count()>=50
    page.select_option('#end','2023')
    page.select_option('#start','2019')
    assert page.input_value('#end')=='2023'
    with page.expect_download() as download:
        page.click('#save')
    assert '12-10-0088-01' in download.value.path().read_text()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if screenshots:
        page.screenshot(path=str(screenshots/f'route-{page.viewport_size["width"]}.png'))
    page.click('#swap')
    page.wait_for_selector('#heading')
    assert page.inner_text('#heading')=='Alberta → British Columbia'
    page.select_option('#product','3')
    page.reload()
    page.wait_for_selector('#heading')
    assert page.input_value('#product')=='3' and page.input_value('#start')=='2019'
    assert page.inner_text('#heading')=='Alberta → British Columbia'


def check_market_links(page, base):
    page.goto(base+'markets/ns-all/')
    page.click('a[href="#compare-markets"]')
    link = page.locator('#compare-markets a[href="../nb-all/"]')
    assert link.inner_text() == 'New Brunswick'
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    link.click()
    assert 'New Brunswick' in page.inner_text('h1')
    assert page.locator('#compare-markets a[href="../ns-all/"]').count() == 1


def check_states(page, base, screenshots):
    page.goto(base)
    page.click('a[href="./states/"]')
    page.wait_for_selector('#plot svg')
    assert page.input_value('#province')=='ON'
    assert page.input_value('#state')=='MI'
    assert 'Michigan' in page.inner_text('#latest')
    assert page.locator('#figures tr').count()>=37
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.select_option('#measure','share')
    assert '%' in page.locator('#plot').text_content()
    page.select_option('#mode','year')
    page.select_option('#start','2017')
    page.select_option('#end','2023')
    assert page.locator('#figures tr').count()==7
    page.select_option('#compare','MI')
    assert page.input_value('#state')=='OH'
    page.locator('#cursor').press('ArrowLeft')
    assert page.input_value('#cursor')=='2022'
    assert '2022' in page.inner_text('#season-title')
    with page.expect_download() as download:page.click('#download')
    csv=download.value.path().read_text()
    assert '12-10-0099-01' in csv and '2017-01' in csv and '2023-12' in csv
    assert len(csv.splitlines())==85
    page.reload()
    page.wait_for_selector('#plot svg')
    assert page.input_value('#start')=='2017' and page.input_value('#state')=='OH'
    assert page.input_value('#cursor')=='2022'
    page.click('#reverse')
    page.wait_for_function("document.querySelector('#definition').textContent.includes('customs clearance')")
    page.click('#more')
    assert page.locator('#state-list button').count()==52
    page.click('#all-goods')
    assert page.locator('#goods-list button').count()==21
    page.select_option('#rank','fall')
    page.locator('#state-list button').first.click()
    page.locator('#goods-list button').first.click()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.click('#energy')
    page.wait_for_function("document.querySelector('#heading').textContent.includes('Alberta')")
    page.locator('#history').scroll_into_view_if_needed()
    page.screenshot(path=str(screenshots/f'states-{page.viewport_size["width"]}.png'))
    page.select_option('#province','NTNU')
    page.wait_for_function("document.querySelector('#heading').textContent.includes('including Nunavut')")
    assert int(page.input_value('#end'))<=1999
    page.select_option('#mode','month')
    page.select_option('#month','3')
    assert page.input_value('#end')=='1999'
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')


def check_mirror(page, base, screenshots=None):
    page.goto(base)
    page.click('a[href="./mirror/"]')
    page.wait_for_selector('#compare')
    assert page.input_value('#partner') == 'USA'
    assert page.input_value('#service') == 'SD'
    assert 'OECD–WTO' in page.inner_text('#source-note')
    assert page.locator('#history tbody tr').count() > 5
    assert 'million' in page.inner_text('#gap')
    assert page.inner_text('#wto-status') and 'Checking' not in page.inner_text('#wto-status')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if screenshots:
        page.screenshot(path=str(screenshots / f'mirror-{page.viewport_size["width"]}.png'))
    page.select_option('#partner', 'GBR')
    page.select_option('#service', 'SC')
    assert 'United Kingdom' in page.inner_text('#title')
    assert 'Transport' in page.inner_text('#title')
    page.locator('#chart button').nth(2).click()
    selected = page.input_value('#year')
    assert page.locator('#chart [aria-pressed=true]').inner_text() == selected
    page.reload()
    page.wait_for_selector('#compare')
    assert page.input_value('#partner') == 'GBR'
    assert page.input_value('#service') == 'SC'
    assert page.input_value('#year') == selected
    page.click('#series summary')
    with page.expect_download() as download:
        page.click('#download')
    csv = download.value.path().read_text()
    assert 'CAN' in download.value.suggested_filename
    assert ',GBR,SC,' + selected + ',' in csv
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')

    # Exercise the second edition and a stale receipt without external requests.
    fixture = json.loads((ROOT / 'web/mirror/edition.json').read_text())
    fixture['source'] = 'wto'
    fixture['historical'] = True
    fixture['rows'] = [row for row in fixture['rows'] if row[:2] != ['MEX', 'SC'] and row[2] <= 2021]
    checked = fixture['checkedAt']
    health = [{'key': 'WTO_API_KEY', 'status': 'ok', 'checkedAt': checked, 'lastSuccessAt': checked}]
    page.route('**/api-health.json', lambda route: route.fulfill(json=health))
    page.route('**/mirror/wto.json', lambda route: route.fulfill(json=fixture))
    try:
        page.reload()
        page.wait_for_selector('#source')
        page.select_option('#source', 'wto')
        assert 'WTO Statistics' in page.inner_text('#source-note')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert 'historical through 2021' in page.inner_text('#source-note')
        page.select_option('#partner', 'MEX')
        assert page.is_disabled('#year') and not page.is_visible('#series')
        assert not page.is_visible('#results')
        assert 'no matching transport' in page.inner_text('#no-pairs')
        page.reload()
        page.wait_for_selector('#no-pairs')
        assert page.input_value('#partner') == 'MEX'
        assert page.input_value('#source') == 'wto'
        page.select_option('#source', 'batis')
        assert page.is_visible('#results') and page.is_visible('#series')
        assert 'Mexico' in page.inner_text('#title')
        page.select_option('#service', 'SD')
        page.select_option('#source', 'wto')
        assert page.is_enabled('#year') and not page.is_visible('#no-pairs')
        health[0]['status'] = 'rejected'
        page.reload()
        page.wait_for_selector('#source')
        assert 'refused access' in page.inner_text('#wto-status')
        assert page.input_value('#source') == 'wto'
        fixture['checkedAt'] = '2001-01-01T00:00:00Z'
        page.reload()
        page.wait_for_selector('#compare')
        assert page.input_value('#source') == 'batis'
        assert 'unavailable' in page.inner_text('#wto-status')
    finally:
        page.unroute('**/api-health.json')
        page.unroute('**/mirror/wto.json')


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "example-tool")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/")
                page.locator("#ranking tr").first.wait_for()
                assert page.locator("#province").input_value() == "NS"
                assert "$" in page.locator("#value").inner_text()
                page.locator("#softwood").click()
                page.wait_for_function("document.querySelector('#period-title').textContent.includes('British Columbia')")
                assert page.locator("#product").input_value() == "softwood"
                page.locator("#mode").select_option("month")
                page.locator("#month").select_option("202301")
                page.wait_for_function("document.querySelector('#comparison').textContent.includes('outside')")
                page.locator("#destination").select_option("US")
                assert page.locator("#series tr").count() == 1
                with page.expect_download() as download:
                    page.locator("#download").click()
                assert download.value.suggested_filename.endswith(".csv")
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                overflowing = page.evaluate("""Array.from(document.querySelectorAll('body *')).filter(el => el.getBoundingClientRect().right > innerWidth && !el.closest('.tablewrap')).map(el => el.tagName + '#' + el.id)""")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), overflowing
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                for width in (320,1280):
                    page.set_viewport_size({"width":width,"height":920})
                    check_market_links(page,f"http://127.0.0.1:{server.server_port}/example-tool/")
                    check_trade(page,f"http://127.0.0.1:{server.server_port}/example-tool/",screenshots)
                    check_mirror(page,f"http://127.0.0.1:{server.server_port}/example-tool/",screenshots)
                    check_states(page,f"http://127.0.0.1:{server.server_port}/example-tool/",screenshots)
                assert not errors, errors
                browser.close()
            print("Browser checks passed: trade presets, date ranges, file export and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
