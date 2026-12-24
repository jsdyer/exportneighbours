"""Collect two independent annual services editions. Only the WTO mode needs a key."""
import csv
from datetime import datetime, timezone
import io
from http.client import HTTPException
import json
from math import isfinite
import os
from pathlib import Path
import sys
import time
import urllib.error
import zipfile
import zlib
import urllib.request
from urllib.parse import parse_qsl, urlsplit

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


class ResponseIssue(ValueError):
    """Only fixed codes from this class may enter the public receipt."""
    CODES = {"size_limit", "encoding", "compression", "utf8", "private_field",
             "incomplete", "empty", "key_format", "json", "dataset", "dimensions", "geography",
             "archive", "unit", "indicator", "frequency", "missing_dimensions", "missing_value",
             "non_ascii_field", "non_ascii_value", "insufficient_pairs", "missing_series",
             "old_series", "coverage_regression"}

    def __init__(self, reason):
        self.reason = reason if reason in self.CODES else "unrecognised"
        super().__init__(self.reason)


def wto_archive(raw):
    # Read one ordinary JSON member in memory. Never extract paths to disk.
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = archive.infolist()
            if len(members) != 1:
                raise ResponseIssue("archive")
            item = members[0]
            if (item.flag_bits & 1 or item.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                    or not item.filename.lower().endswith(".json")):
                raise ResponseIssue("archive")
            if item.file_size > LIMIT:
                raise ResponseIssue("size_limit")
            with archive.open(item) as member:
                payload = member.read(LIMIT + 1)
            if len(payload) != item.file_size:
                raise ResponseIssue("incomplete")
            return payload
    except (zipfile.BadZipFile, EOFError, RuntimeError, zlib.error):
        raise ResponseIssue("archive") from None


def inflate(raw, bits):
    decoder = zlib.decompressobj(bits)
    try:
        result = decoder.decompress(raw, LIMIT + 1)
    except zlib.error:
        raise ResponseIssue("compression") from None
    if len(result) > LIMIT:
        raise ResponseIssue("size_limit")
    if not decoder.eof or decoder.unused_data:
        raise ResponseIssue("compression")
    return result


def decode_wto_text(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    if raw.startswith(b"{\x00"):
        return raw.decode("utf-16-le")
    if raw.startswith(b"\x00{"):
        return raw.decode("utf-16-be")
    if raw.lstrip().startswith(b"{"):
        # Preserve undecodable bytes verbatim through JSON tokenization. Only
        # ignored display labels may contain them. Never copy provider text.
        return raw.decode("utf-8", errors="surrogateescape")
    return raw.decode("utf-8-sig")


def decode_response(response, key):
    if response.status != 200:
        raise urllib.error.HTTPError(None, response.status, "Unexpected status", {}, None)
    raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ResponseIssue("size_limit")
    length = response.headers.get("Content-Length")
    if response.headers.get("Content-Range") or (length is not None and
            (not length.isdecimal() or int(length) != len(raw))):
        raise ResponseIssue("incomplete")
    encoding = response.headers.get("Content-Encoding", "identity").lower().strip()
    if encoding == "gzip" or (key and encoding == "identity" and raw.startswith(b"\x1f\x8b")):
        raw = inflate(raw, 31)
    elif encoding == "deflate" or (key and encoding == "identity" and
            raw.startswith((b"x\x01", b"x\x5e", b"x\x9c", b"x\xda"))):
        raw = inflate(raw, 15)
    elif encoding != "identity":
        raise ResponseIssue("encoding")
    elif key and raw.startswith(b"PK\x03\x04"):
        raw = wto_archive(raw)
    if not raw:
        raise ResponseIssue("empty")
    if key and key.encode() in raw:
        raise ResponseIssue("private_field")
    try:
        text = decode_wto_text(raw) if key else raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ResponseIssue("utf8") from None
    if key and key in text:
        raise ResponseIssue("private_field")
    return text


def read(url, key=None):
    headers = {"User-Agent": "CoolCode Export Neighbours (+https://coolcode.ca/exportneighbours/)"}
    if key:
        if not url.startswith(WTO + "?"):
            raise ValueError("Wrong API origin")
        if not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
            raise ResponseIssue("key_format")
        headers.update({"Ocp-Apim-Subscription-Key": key, "Accept": "application/json",
                        "Accept-Encoding": "gzip, deflate"})
    payload = None
    if key:
        fields = dict(parse_qsl(urlsplit(url).query))
        if fields.get("pc") in SECTORS:
            # Only the smaller read-only follow-up queries use the JSON form.
            fields["max"] = int(fields["max"])
            fields["lang"] = int(fields["lang"])
            headers["Content-Type"] = "application/json"
            url = WTO
            payload = json.dumps(fields).encode()
    req = urllib.request.Request(url, data=payload, headers=headers)
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=40) as response:
        return decode_response(response, key)


def urls(provider, last):
    # WTO: r is reporter, p is partner, pc is product/sector, ps is period.
    if provider == "wto":
        codes = ",".join(PARTNERS.values())
        # Ask for machine headings and full dimensions in both flow directions.
        options = f"&pc=SC,SD&ps=2005-{last}&fmt=json&head=M&mode=full&max=1000&lang=1"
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


def extract_wto(text, flow, summary=None):
    def fields(pairs):
        # Some clients use lower camel case. Reject ambiguous names.
        if any(not name.isascii() for name, value in pairs):
            raise ResponseIssue("non_ascii_field")
        row = {name[:1].upper()+name[1:]: value for name, value in pairs}
        if len(row) != len(pairs):
            raise ValueError("Duplicate WTO field")
        return row
    try:
        payload = json.loads(text, object_pairs_hook=fields)
    except json.JSONDecodeError:
        raise ResponseIssue("json") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("Dataset"), list):
        raise ResponseIssue("dataset")
    dataset = payload["Dataset"]
    if summary is None:
        summary = {}
    summary["received"] = summary.get("received", 0) + len(dataset)
    used = {"IndicatorCode", "Unit", "FrequencyCode", "ReportingEconomyCode", "PartnerEconomyCode",
            "ProductOrSectorCode", "Year", "Value", "ValueFlagCode", "FlagCode"}
    for row in dataset:
        if not isinstance(row, dict) or not {"IndicatorCode", "Unit", "ReportingEconomyCode",
                "PartnerEconomyCode", "ProductOrSectorCode", "Year"} <= row.keys():
            raise ResponseIssue("missing_dimensions")
        if "Value" not in row:
            raise ResponseIssue("missing_value")
        if any(isinstance(row[name], str) and not row[name].isascii() for name in row.keys() & used):
            raise ResponseIssue("non_ascii_value")
        if row["IndicatorCode"] != f"ITS_CS_A{flow}6":
            raise ResponseIssue("indicator")
        if not isinstance(row["Unit"], str) or row["Unit"].strip().lower() not in {"million us dollar", "million us dollars"}:
            raise ResponseIssue("unit")
        if row.get("FrequencyCode", "A") != "A":
            raise ResponseIssue("frequency")
        origin, dest = (str(row[k]).zfill(3) for k in ("ReportingEconomyCode", "PartnerEconomyCode"))
        if flow == "M":
            origin, dest = dest, origin
        if origin != "124" or dest not in CODES:
            raise ResponseIssue("geography")
        flags = [row.get(k) for k in ("ValueFlagCode", "FlagCode") if row.get(k) not in (None, "", "A")]
        if row["Value"] is None:
            bucket = "missingValue"
        elif flags:
            # Report counts against a closed vocabulary only. No response strings.
            marker = str(flags[0])
            bucket = {"E":"flagE", "P":"flagP", "R":"flagR", "0":"flagZero",
                      "1":"flagOne", "-":"flagDash", "_":"flagUnderscore"}.get(marker, "otherFlag")
            if not marker.strip():
                bucket = "flagWhitespace"
        else:
            yield CODES[dest], row["ProductOrSectorCode"], row["Year"], row["Value"]
            continue
        summary[bucket] = summary.get(bucket, 0) + 1


def historical_coverage(coverage):
    """Baseline from four successful response pairs on 23–24 December 2026.

    These bilateral reports have different coverage from the current BaTIS
    edition. Require both directions and every historically matched series.
    """
    exports, imports = coverage["X"], coverage["M"]
    return (coverage["latestYear"] >= 2021 and coverage["matched"] >= 182
            and exports["eligible"] >= 272 and not exports["missing"]
            and imports["eligible"] >= 229 and imports["missing"] in ([], ["MEX-SC"])
            and coverage["missing"] == imports["missing"])


def collect(provider, at, key=None, fetch=read, pause=time.sleep, trace=None):
    last = int(at[:4]) - 1
    trace = {} if trace is None else trace
    trace["requests"] = 0
    links = []
    summary = {}

    def request(url, flow, sector=None):
        if trace["requests"]:
            pause(2.5 if sector else 1.25)
        trace.update(requests=trace["requests"] + 1, flow=flow, sector=sector or "both", stage="request")
        text = fetch(url, key)
        trace["stage"] = "validation"
        records = {}
        observations = (extract_wto(text, flow, summary.setdefault(flow, {})) if provider == "wto"
                        else extract_batis(text, flow))
        for country, reported, year, value in observations:
            if (reported not in SECTORS or (sector and reported != sector)
                    or not str(year).isdigit() or not 2005 <= int(year) <= last
                    or isinstance(value, bool) or not isfinite(float(value)) or float(value) < 0):
                raise ValueError("Invalid observation")
            index = (country, reported, int(year))
            if index in records:
                raise ValueError("Duplicate observation")
            records[index] = float(value)
        links.append(url)
        return records

    flows = []
    for flow, url in zip("XM", urls(provider, last)):
        try:
            observations = request(url, flow)
        except urllib.error.HTTPError as error:
            # Only try smaller queries after a transient server error. Never retry
            # access denials, quota errors, redirects or a rejected data contract.
            if (provider != "wto" or error.code not in (500, 502, 503, 504)
                    or error.headers and error.headers.get("Retry-After")):
                raise
            error.close()
            observations = {}
            for sector in ("SC", "SD"):
                part = url.replace("pc=SC,SD&", f"pc={sector}&")
                observations.update(request(part, flow, sector))
        flows.append(observations)
    trace["stage"] = "matching"
    exports, imports = flows
    rows = [[*k, exports[k], imports[k]] for k in sorted(exports.keys() & imports.keys())]
    latest = max((row[2] for row in rows), default=None)
    series = {tuple(row[:2]) for row in rows}
    missing = [p+"-"+s for p in PARTNERS for s in SECTORS if (p, s) not in series]
    if provider == "wto":
        for flow, records in zip("XM", flows):
            summary[flow]["eligible"] = len(records)
            available = {(p,s) for p,s,y in records}
            summary[flow]["missing"] = [p+"-"+s for p in PARTNERS for s in SECTORS if (p,s) not in available]
        trace["coverage"] = dict(summary, matched=len(rows), latestYear=latest, missing=missing)
    if len(rows) < 80:
        raise ResponseIssue("insufficient_pairs")
    edition = {"source": provider, "checkedAt": at, "count": len(rows), "queries": links, "rows": rows}
    if latest < last - 3 or missing:
        if provider != "wto" or not historical_coverage(trace["coverage"]):
            raise ResponseIssue("old_series" if latest < last - 3 else "missing_series")
        # Never fill a gap from another provider or promote the archive to a current release.
        edition["historical"] = trace["coverage"]["historical"] = True
    return edition


def save(path, data):
    path.parent.mkdir(exist_ok=True)
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    pending.replace(path)


def refresh(provider, key, at, web=WEB, fetch=read, pause=time.sleep):
    path = web / "mirror" / ("wto.json" if provider == "wto" else "edition.json")
    previous = json.loads(path.read_text()) if path.exists() else {}
    status = "missing"
    code = reason = None
    trace = {}
    if provider == "batis" or key:
        try:
            edition = collect(provider, at, key, fetch, pause, trace)
            trace["stage"] = "coverage"
            before = {tuple(row[:3]) for row in previous.get("rows", [])}
            after = {tuple(row[:3]) for row in edition["rows"]}
            # Reject a downgrade of a full edition or the loss of any archived pair.
            if (edition.get("historical") and before and not previous.get("historical")
                    or previous.get("historical") and not before <= after):
                raise ResponseIssue("coverage_regression")
            if before and (len(before & after) < len(before) * .9 or
                           max(r[2] for r in before) > max(r[2] for r in after)):
                raise ResponseIssue("coverage_regression")
            save(path, edition)
            if edition.get("historical"):
                print(f"WTO historical comparison through {trace['coverage']['latestYear']}, "
                      f"{edition['count']} matched pairs. Unavailable series: {trace['coverage']['missing']}")
            status = "ok"
        except urllib.error.HTTPError as error:
            code = error.code
            status = {401: "rejected", 403: "rejected", 429: "quota"}.get(
                code, "upstream" if code >= 500 else "invalid")
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            status, reason = "upstream", "connection"
        except HTTPException:
            status, reason = "upstream", "protocol"
        except ResponseIssue as error:
            status, reason = "invalid", error.reason
        except KeyError:
            status, reason = "invalid", "missing_field"
        except Exception:
            # Never expose response bodies, exception messages or request headers.
            status, reason = "invalid", "unrecognised"
    if provider == "wto":
        receipt = {"key": "WTO_API_KEY", "status": status, "checkedAt": at,
                   "lastSuccessAt": at if status == "ok" else previous.get("checkedAt")}
        if code:
            receipt["httpStatus"] = code
        if reason:
            receipt["reason"] = reason
        if trace:
            # Only fields assigned locally. No exceptions, raw URLs, headers or provider text.
            receipt["requests"] = trace["requests"]
            if "coverage" in trace:
                receipt["coverage"] = trace["coverage"]
            if status != "ok":
                receipt["stage"] = trace["stage"]
                if trace["stage"] in {"request", "validation"}:
                    receipt.update(flow=trace["flow"], sector=trace["sector"])
        save(web / "api-health.json", [receipt])
    print(f"{provider}: {status}" + (f" (HTTP {code})" if code else "") + (f" [{reason}]" if reason else ""))
    return status


if __name__ == "__main__":
    mode = "batis" if sys.argv[1:] == ["--batis"] else "wto"
    token = os.environ.get("WTO_API_KEY", "").strip() if mode == "wto" else None
    result = refresh(mode, token, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    if result != "ok":
        raise SystemExit(1)
