"""Check WTO time-series coverage without logging credentials or response bodies."""
import json
import os
import re
import time
import urllib.error
import urllib.request

BASE = "https://api.wto.org/timeseries/v1/"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(path, key):
    req = urllib.request.Request(BASE + path, headers={
        "Accept": "application/json",
        "Ocp-Apim-Subscription-Key": key,
        "User-Agent": "CoolCode Export Neighbours (+https://coolcode.ca/exportneighbours/)",
    })
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as stream:
        raw = stream.read(4_000_001)
        if len(raw) > 4_000_000 or stream.status != 200:
            raise ValueError("unexpected response")
    if key.encode() in raw:
        raise ValueError("unexpected response")
    return json.loads(raw)


def describe(data):
    fields = lambda row: sorted(k for k in row if re.fullmatch(r"[A-Za-z]{1,28}", k))
    if isinstance(data, dict):
        print("Sections", fields(data))
        data = data.get("Dataset", data.get("dataset", []))
    if not data:
        print("No observations")
        return
    print("Rows", len(data), "fields", fields(data[0]))
    for row in data:
        code = row.get("code") or row.get("Code")
        if code and re.fullmatch(r"ITS_MTV_A[XM].*|ITS_CS_A[XM].*|HS_[A-Z0-9_]+", code) and re.fullmatch(r"[A-Z_0-9]{1,25}", code):
            print("Series", code, {k: v for k, v in row.items() if k in ("name", "partner", "hasPartner", "products") and re.fullmatch(r"[A-Za-z0-9,() ./$-]{1,150}", str(v))})
    for row in data[:1]:
        for field in ("IndicatorCode", "ReportingEconomyCode", "PartnerEconomyCode", "ProductOrSectorCode",
                      "ProductOrSector", "Unit", "UnitCode", "FrequencyCode", "Year", "PartnerEconomy", "FlagCode"):
            value = str(row.get(field))
            if re.fullmatch(r"[A-Za-z0-9,() ./$-]{1,90}", value):
                print("Dimension", field, value)


if __name__ == "__main__":
    api_key = os.environ.get("WTO_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("WTO_API_KEY missing")
    for path in ["indicators", "data?i=ITS_MTV_AX&r=124&p=842&ps=2023", "data?i=ITS_MTV_AM&r=842&p=124&ps=2023", "data?i=ITS_MTV_AX&r=124&ps=2023"]:
        time.sleep(1.25)
        print("WTO", path)
        try:
            describe(request(path, api_key))
        except urllib.error.HTTPError as error:
            print("WTO HTTP", error.code)
            if error.code in (401, 403, 429):
                raise SystemExit("Access unavailable")
        except Exception as error:
            print("WTO unavailable", type(error).__name__)
