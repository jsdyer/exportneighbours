# Export Neighbours

[Explore export destinations on CoolCode](https://coolcode.ca/exportneighbours/)

<!-- coolcode:guide -->
Search international goods by name or HS code. Try maple syrup from Quebec or cars from Ontario. Select a destination in the ranking to see its monthly share and share the comparison link. For trade inside Canada, compare Nova Scotia’s exports before and after adjusting for prices, or follow one route such as British Columbia to Alberta. Route estimates arrive later than provincial totals.
<!-- /coolcode:guide -->

## Trade within Canada

[Compare interprovincial exports](https://coolcode.ca/exportneighbours/interprovincial/). The two annual tables describe different questions. Both use millions of Canadian dollars.

- [Statistics Canada Table 36-10-0222-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610022201) supplies exports to other provinces, with separate goods and services series. The view begins in 1999 so Nunavut and the Northwest Territories have separate entries. Use the published Canada total. For each province or territory you can also compare volumes in chained 2017 dollars. Chained amounts need not add up. The table has no corresponding national chained series.
- [Table 12-10-0088-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1210008801) supplies origin-to-destination estimates at current basic prices from 2007. We use each origin’s “To” rows for other provinces and territories. Product names and IDs follow that table. Comparison years and coverage can differ from the annual accounts. The 2014 revision affects comparisons across that boundary.

Missing route entries remain unavailable. Recorded zeros may reflect rounding. Growth is unavailable when the starting value is zero. A change in annual sales cannot identify the effect of a policy. Timing, price changes, demand and other events all matter. Each link stores the selection and each CSV gives the full series with source and retrieval date.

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

Public GitHub repositories can have scheduled workflows disabled after 60 days of inactivity. A separate weekly [schedule guard](.github/workflows/schedule-guard.yml) calls GitHub's enable-workflow API for an explicit list of refresh workflows and itself. It can restore workflows disabled for inactivity, preserves manually disabled workflows, and runs independently of collection failures.

This is an interim mitigation, not a scheduling guarantee: GitHub does not document active-workflow renewal as a permanent exemption, and scheduled runs can be delayed or dropped. A scheduler on our own Linux server is the planned independent trigger. The guard does not collect data, create dummy commits, or change source/check timestamps; successful collection and published data freshness still need monitoring.
<!-- /schedule-reliability -->
