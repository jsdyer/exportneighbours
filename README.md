# Export Neighbours

[Explore export destinations on CoolCode](https://coolcode.ca/exportneighbours/)

<!-- coolcode:guide -->
Search international goods by name or HS code. Try maple syrup from Quebec or cars from Ontario. Select a destination in the ranking to see its monthly share and share the comparison link. For trade inside Canada, compare Nova Scotia’s exports before and after adjusting for prices, or follow one route such as British Columbia to Alberta. Route estimates arrive later than provincial totals.
Open U.S. states to compare two partners over the same months each year. Try Ontario transport equipment, compare Michigan and Ohio, then switch to shares. Move the year slider to inspect individual months. Reverse direction to see imports by Canadian customs clearance. Choose a state or a goods section in the ranking to redraw the history.
Open Services mirror to see what U.S. visitors spent in Canada from both countries’ perspectives. Choose transport to see a different sector. A gap is a reporting difference for one flow of services.
<!-- /coolcode:guide -->

## Trade by U.S. state

[Compare Canadian trade with individual U.S. states](https://coolcode.ca/exportneighbours/states/). [Statistics Canada Table 12-10-0099-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1210009901) supplies monthly customs values from January 1990. Domestic exports use Canadian production origin and the last known U.S. destination. Imports use U.S. production origin and Canadian customs clearance. Neither direction identifies freight routes or the point of final use. Re-exports and services are excluded. These series should not be subtracted to calculate an official trade balance.

The explorer covers all 50 states, Washington D.C., the residual category, the national U.S. total, Canada and every province and territory. The combined Northwest Territories including Nunavut ends in March 1999. Separate series start in April 1999. A year is shown only when its selected months fit within that geography’s dates. A missing month leaves the period unavailable. The chart compares full calendar years, January through a chosen month, or that month alone. A state’s share uses the published all-U.S. figure for the same area, direction, months and product. Section shares use the published all-goods figure on that route. A zero denominator gives no share. State ranking changes are dollar differences between the two endpoints. Prices and exchange rates affect all current-dollar comparisons.

The source reports thousands of nominal CAD. The browser multiplies by 1,000 exactly once. A published zero can reflect rounding. The 21 product labels shorten Harmonized System sections. Full descriptions appear beside the selector and in downloads. Monthly CSV covers both selected states and the published U.S. total for the selected months. Ranking CSV includes every listed partner. Share links preserve the filters and the highlighted year in the URL fragment. Only the selected geography and direction determine the saved data file fetched from CoolCode.

### Reproducing the state data

The existing Tuesday workflow runs `python3 scripts/states.py` after the international and internal trade refresh. No key is required. The collector checks [StatCan WDS](https://www150.statcan.gc.ca/t1/wds/rest/getCubeMetadata) with product ID 12100099. A matching reference period and release date reuse the validated snapshot and update the check date. On a new release it downloads the [full English ZIP](https://www150.statcan.gc.ca/n1/tbl/csv/12100099-eng.zip). To force a rebuild, pass `--archive /path/to/12100099-eng.zip` for the matching published release. The collector uses Python 3, system unzip and a C++17 compiler supplied on the Linux runner. The ordinary offline build needs Python only.

The source CSV exceeds 3 GB uncompressed. A streaming reader in `scripts/states.cpp` selects domestic exports (coordinate 2) and total imports (4), preserving geography, HS section and partner coordinates. It rejects unexpected units, changed precision and duplicate cells. Empty or suppressed values stay null. The refresh validates dimensions, endpoints, series counts and the ZIP integrity before packaging compressed JSON. A failed refresh leaves the last successful deployment online. The offline builder checks SHA-256 for each geography and direction before publishing. Arrays follow the source’s order of sections, then partners, then month from January 1990, with zero-based indices. The [published catalogue](https://coolcode.ca/exportneighbours/states/edition.json) includes labels, endpoints and release dates. Adapted under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence).

## Trade within Canada

[Compare interprovincial exports](https://coolcode.ca/exportneighbours/interprovincial/). The two annual tables describe different questions. Both use millions of Canadian dollars.

- [Statistics Canada Table 36-10-0222-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610022201) supplies exports to other provinces, with separate goods and services series. The view begins in 1999 so Nunavut and the Northwest Territories have separate entries. Use the published Canada total. For each province or territory you can also compare volumes in chained 2017 dollars. Chained amounts need not add up. The table has no corresponding national chained series.
- [Table 12-10-0088-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1210008801) supplies origin-to-destination estimates at current basic prices from 2007. We use each origin’s “To” rows for other provinces and territories. Product names and IDs follow that table. Comparison years and coverage can differ from the annual accounts. The 2014 revision affects comparisons across that boundary.

Missing route entries remain unavailable. Recorded zeros may reflect rounding. Growth is unavailable when the starting value is zero. A change in annual sales cannot identify the effect of a policy. Timing, price changes, demand and other events all matter. Each link stores the selection and each CSV gives the full series with source and retrieval date.

## Compare destination reports

On a [market report](https://coolcode.ca/exportneighbours/markets/ns-lobster/#compare-markets), follow the same product to other provinces and territories with positive published totals over the same months. For example, compare Nova Scotia’s lobster destinations with New Brunswick’s. The amounts beside each link cover all destinations. Broader and narrower product links stay within the same province or territory. These categories overlap, so do not add their totals.

## What goes into an international share

The source is Statistics Canada’s [Canadian International Merchandise Trade domestic exports files](https://open.canada.ca/data/en/dataset/2909a648-5753-4924-878a-b069392d9cde), using customs-basis values in current Canadian dollars. The province or territory of origin identifies where the goods were produced. The destination is the last country known when the goods were exported. Re-exports are excluded. A destination share describes trade value. Prices and quantities can both change.

Each period sums monthly export values to every destination for the same origin and product, including smaller destinations hidden in the initial eight-row view. A destination without a reported row contributes no recorded dollars. A share is available only when its denominator is positive. January through September is compared with January through September a year earlier, including when later months of that prior year are available. The first year has no prior-period comparison. A change from 40% to 45% is a five-percentage-point gain. Revisions in the annual source archives replace previous values.

[The product list](scripts/products.py) defines each selection by its Harmonized System (HS) codes. Short names help with discovery. The results show the precise codes. For example, Quebec maple products cover maple sugar and maple syrup together (170220). The softwood selection combines 440711, 440712, 440713, 440714 and 440719. The lobster selections exclude rock lobster and crawfish.

The current list has 129 choices including all merchandise. Each is a separate selection. A detailed commodity can also contribute to a broader heading, chapter and overall total. Never add overlapping groups. All merchandise and the broad two-digit chapters come from the HS2 file. Four-digit headings and six-digit commodities use the HS6 file. US state rows are summed to the United States. We never sum the HS2, HS6 and HS8 files together.

## Data and reuse

The checked edition starts in January 2023. [Edition metadata](https://coolcode.ca/exportneighbours/data/edition.json) includes every covered month, ISO-style source destination codes, product definitions, retrieval date and source archive links. The [full gzip-compressed CSV](https://coolcode.ca/exportneighbours/data/exports.csv.gz) has columns for month (YYYYMM), province code, destination code, product key and nominal domestic export CAD. Files retain only reported rows. The destination and product dictionaries are in the edition metadata. A weekly refresh checks for Statistics Canada’s monthly updates and revisions. A failed or regressing refresh leaves the previous release online.

Contains information adapted from Statistics Canada and used under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence). The processing and presentation are CoolCode’s. Visitors load saved trade files from CoolCode. Filters and downloads are calculated in the browser. The site’s standard visit counter and issue reporting are linked on the page.

## Build

Downloads are size-bounded and checked for ZIP integrity before they are accepted.
A transient network error, server error or invalid ZIP gets one retry after five
seconds. HTTP 403/429 responses are left to the independent watchdog's later retry;
they are not hammered within a run. Diagnostics name the archive URL, response type
and bytes received without logging response bodies. Failed attempts leave the last
published edition and its retrieval date unchanged. `--cache DIR` accepts validated
`YYYY.zip` archives; invalid supplied archives fail clearly and are not overwritten. For a completely offline refresh, include the two Statistics Canada whole-table CSV archives as `36100222.zip` and `12100088.zip`. The weekly job checks both annual tables along with the monthly customs files. The build validates coverage and dates before replacing the snapshots and splits the route data by origin for browser use.

Use Python 3.12 and Node.js 22+. Run `python3 scripts/refresh.py` to retrieve and validate the official archives, or use the committed edition for an offline build. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, then `python3 scripts/build.py`. Serve `dist/` locally. For the browser checks install the Playwright dependency from `tests/browser-requirements.txt` and Chromium, then run `python3 tests/browser_smoke.py`. You can set `CHROMIUM_PATH` to a local Chromium executable. The published HTML includes static Dataset structured data pointing to the compressed CSV.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [pages.yml](.github/workflows/pages.yml) and [wto.yml](.github/workflows/wto.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/exportneighbours/actions) with the published timestamps in the [target list](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/refresh-watchdog/targets.json).
<!-- /schedule-reliability -->

The Pages workflow queues overlapping main builds and checks the current revision under the deployment lock. This prevents a slower build from publishing an older provider receipt over a newer one. When a deployment is skipped, check the build on the current main revision.

## Annual mirror comparisons for services

Canadian exports of travel and transport services are matched to each partner’s imports from Canada, by year and sector. Values are current US dollars in millions. A positive gap means the importing partner recorded more. These are national balance-of-payments services figures. Do not combine them with provincial merchandise flows in Canadian dollars.

* OECD (2026), [OECD–WTO Balanced Trade in Services (BaTIS)](https://data-explorer.oecd.org/vis?df%5Bag%5D=OECD.SDD.TPS&df%5Bid%5D=DSD_BATIS%40DF_BATIS&df%5Bvs%5D=1.0), OECD Data Explorer. Exact access time and SDMX query URLs are in [edition.json](web/mirror/edition.json). We select the reported series (N) with normal observation status (A). Reported values can be rescaled to world totals. Adjusted, balanced and imputed observations are excluded. See [OECD terms](https://www.oecd.org/en/about/terms-conditions.html). Retain this acknowledgement and require downstream users to do the same.
* [WTO Statistics on Trade in Commercial Services](https://data.wto.org/dataset/comservices), annual indicators ITS_CS_AX6 and ITS_CS_AM6. A separate edition is saved after successful validation. The parser checks both ValueFlagCode and FlagCode and excludes flagged estimates where identified. These are distinct releases and their coverage and revisions may differ. The WTO merchandise indicators available for Canada have no individual partner breakdown.
* Both sources use EBOPS 2010 transport (SC) and travel (SD). Rows contain partner ISO alpha-3, sector, calendar year, Canadian exports and partner imports. Only complete pairs are kept. Gaps can reflect timing, classification and different surveys. Missing matches are unknown. The observations begin in 2005 where available, ending at the latest matching completed year.

Run `python3 scripts/wto.py --batis` for the open joint dataset. **Refresh WTO services** runs Tuesdays at 10:37 UTC and on manual dispatch. The separate WTO query reads the repository secret `WTO_API_KEY` in one trusted main-branch step. The collector requests one direction at a time with at least 1.25 seconds between calls. For HTTP 500, 502, 503 or 504 without a Retry-After header it tries that direction once in two smaller requests, one JSON POST query per sector to the same endpoint, pausing 2.5 seconds before each. A failed part stops the run. There are at most six calls. Authentication and quota errors stop immediately. A failed receipt identifies the stage and, where applicable, the direction and sector. Local failures include fixed reasons such as `incomplete`, `size_limit`, `private_field` or `dataset`. The collector requests gzip or DEFLATE, and accepts only complete bounded streams. It recognizes single-file JSON ZIPs and UTF-16 byte order marks. Some WTO replies contain non-UTF-8 text. The reader preserves undecodable bytes during JSON parsing and requires ASCII field names and ASCII strings in every consumed code, unit, flag, year and value. Unused labels never enter the published comparison. It rejects truncated responses, data over 2 MB before or after decompression and responses that echo the subscription key. Receipts omit headers, raw response content and exception text. Only successful query URLs without credentials enter an edition. Missing credentials, access denials, quota limits, upstream errors and invalid responses are recorded in `web/api-health.json`. After matching, its coverage summary counts received, flagged, missing and eligible rows by flow, matched annual pairs and missing partner–sector combinations. A valid edition needs at least 80 annual pairs, all 16 partner–sector combinations and a latest year within three years of the last completed calendar year. Failed checks keep the last valid edition, write a receipt and fail the workflow. Each manual check requests a fresh Pages build, including on failure. Weekly Pages builds run at 12:36 UTC. User selections stay in the URL fragment. Visitors fetch static files from the site and make no direct API calls.
