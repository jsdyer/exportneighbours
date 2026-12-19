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
    for path in ["data?i=ITS_CS_AX6&r=124&p=842&pc=SOX&ps=2023&fmt=json&lang=1",
                 "data?i=ITS_CS_AM6&r=842&p=124&pc=SOX&ps=2023&fmt=json&lang=1",
                 "data?i=ITS_CS_AX6&r=124&p=826&pc=SOX&ps=2022-2024&fmt=json&lang=1"]:
        time.sleep(1.25)
        print("WTO", path)
        try:
            describe(request(path, api_key))
        except urllib.error.HTTPError as error:
            print("WTO HTTP", error.code)
            if error.code in (401, 403, 429):
                raise SystemExit("Access unavailable")
            if error.code >= 500:
                raise SystemExit("Upstream service unavailable")
        except Exception as error:
            raise SystemExit("WTO invalid or unavailable")
