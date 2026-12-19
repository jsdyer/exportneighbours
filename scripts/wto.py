"""Collect two independent annual services editions. Only the WTO mode needs a key."""
import csv
from datetime import datetime, timezone
import io
import json
from math import isfinite
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

WEB = Path(__file__).resolve().parents[1] / "web"
WTO = "https://api.wto.org/timeseries/v1/data"
OECD = "https://sdmx.oecd.org/public/rest/v1/data/OECD.SDD.TPS,DSD_BATIS@DF_BATIS,1.0/"
PARTNERS = {"USA": "840", "GBR": "826", "AUS": "036", "FRA": "250",
            "ITA": "380", "JPN": "392", "MEX": "484", "NLD": "528"}
CODES = {code: iso for iso, code in PARTNERS.items()}
SECTORS = ("SD", "SC")
LIMIT = 2_000_000


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read(url, key=None):
    headers = {"User-Agent": "CoolCode Export Neighbours (+https://coolcode.ca/exportneighbours/)"}
    if key:
        if not url.startswith(WTO + "?"):
            raise ValueError("Wrong API origin")
        headers.update({"Ocp-Apim-Subscription-Key": key, "Accept": "application/json"})
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=40) as response:
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT or response.status != 200 or (key and key.encode() in raw):
            raise ValueError("Unexpected response")
    return raw.decode("utf-8-sig")


def urls(provider, last):
    # WTO: r is reporter, p is partner, pc is product/sector, ps is period.
    if provider == "wto":
        codes = ",".join(PARTNERS.values())
        options = f"&pc=SC,SD&ps=2005-{last}&fmt=json&lang=1"
        return [f"{WTO}?i=ITS_CS_AX6&r=124&p={codes}" + options,
                f"{WTO}?i=ITS_CS_AM6&r={codes}&p=124" + options]
    countries = "+".join(PARTNERS)
    options = f".S.SC+SD.A.USD_EXC.N?startPeriod=2005&endPeriod={last}&format=csvfile"
    return [OECD + pair + options for pair in (f"CAN.{countries}.X", f"{countries}.CAN.M")]


def extract_batis(text, flow):
    for row in csv.DictReader(io.StringIO(text)):
        if (row["DATAFLOW"] != "OECD.SDD.TPS:DSD_BATIS@DF_BATIS(1.0)"
                or (row["TRADE_FLOW"], row["PRODUCT_TYPE"], row["FREQ"], row["ADJUSTMENT"]) != (flow, "S", "A", "N")
                or (row["UNIT_MEASURE"], row["CURRENCY"], row["UNIT_MULT"]) != ("USD_EXC", "USD", "6")):
            raise ValueError("Unexpected OECD dimensions")
        origin, dest = row["REF_AREA"], row["COUNTERPART_AREA"]
        if flow == "M":
            origin, dest = dest, origin
        if origin != "CAN" or dest not in PARTNERS:
            raise ValueError("Unexpected OECD geography")
        # Even the reported series contains observations marked as imputed.
        if row["OBS_STATUS"] == "A":
            yield dest, row["SERVICE"], row["TIME_PERIOD"], row["OBS_VALUE"]


def extract_wto(text, flow):
    dataset = json.loads(text)["Dataset"]
    if not isinstance(dataset, list):
        raise ValueError("Missing WTO observations")
    for row in dataset:
        if (row["IndicatorCode"] != f"ITS_CS_A{flow}6"
                or row["Unit"].strip().lower() not in {"million us dollar", "million us dollars"}
                or row.get("FrequencyCode", "A") != "A"):
            raise ValueError("Unexpected WTO dimensions")
        origin, dest = (str(row[k]).zfill(3) for k in ("ReportingEconomyCode", "PartnerEconomyCode"))
        if flow == "M":
            origin, dest = dest, origin
        if origin != "124" or dest not in CODES:
            raise ValueError("Unexpected WTO geography")
        if row.get("FlagCode") in (None, "", "A") and row["Value"] is not None:
            yield CODES[dest], row["ProductOrSectorCode"], row["Year"], row["Value"]


def collect(provider, at, key=None, fetch=read, pause=time.sleep):
    last = int(at[:4]) - 1
    links = urls(provider, last)
    extract = extract_wto if provider == "wto" else extract_batis
    flows = []
    for flow, url in zip("XM", links):
        if flows:
            pause(1.25)
        observations = {}
        for country, sector, year, value in extract(fetch(url, key), flow):
            if (sector not in SECTORS or not str(year).isdigit() or not 2005 <= int(year) <= last
                    or isinstance(value, bool) or not isfinite(float(value)) or float(value) < 0):
                raise ValueError("Invalid observation")
            index = (country, sector, int(year))
            if index in observations:
                raise ValueError("Duplicate observation")
            observations[index] = float(value)
        flows.append(observations)
    exports, imports = flows
    rows = [[*k, exports[k], imports[k]] for k in sorted(exports.keys() & imports.keys())]
    if (len(rows) < 80 or max(r[2] for r in rows) < last - 3 or
            any(not any(r[:2] == [p, s] for r in rows) for p in PARTNERS for s in SECTORS)):
        raise ValueError("Insufficient matched coverage")
    return {"source": provider, "checkedAt": at, "count": len(rows), "queries": links, "rows": rows}


def save(path, data):
    path.parent.mkdir(exist_ok=True)
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    pending.replace(path)


def refresh(provider, key, at, web=WEB, fetch=read, pause=time.sleep):
    path = web / "mirror" / ("wto.json" if provider == "wto" else "edition.json")
    previous = json.loads(path.read_text()) if path.exists() else {}
    status = "missing"
    code = None
    if provider == "batis" or key:
        try:
            edition = collect(provider, at, key, fetch, pause)
            before = {tuple(row[:3]) for row in previous.get("rows", [])}
            after = {tuple(row[:3]) for row in edition["rows"]}
            if before and (len(before & after) < len(before) * .9 or
                           max(r[2] for r in before) > max(r[2] for r in after)):
                raise ValueError("Coverage regressed")
            save(path, edition)
            status = "ok"
        except urllib.error.HTTPError as error:
            code = error.code
            status = {401: "rejected", 403: "rejected", 429: "quota"}.get(
                code, "upstream" if code >= 500 else "invalid")
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            status = "upstream"
        except Exception:
            # Never expose response bodies, exception messages or request headers.
            status = "invalid"
    if provider == "wto":
        receipt = {"key": "WTO_API_KEY", "status": status, "checkedAt": at,
                   "lastSuccessAt": at if status == "ok" else previous.get("checkedAt")}
        if code:
            receipt["httpStatus"] = code
        save(web / "api-health.json", [receipt])
    print(f"{provider}: {status}" + (f" (HTTP {code})" if code else ""))
    return status


if __name__ == "__main__":
    mode = "batis" if sys.argv[1:] == ["--batis"] else "wto"
    token = os.environ.get("WTO_API_KEY", "").strip() if mode == "wto" else None
    result = refresh(mode, token, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    if result != "ok":
        raise SystemExit(1)
