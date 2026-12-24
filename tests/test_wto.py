from contextlib import redirect_stdout
import io
import gzip
import zipfile
import zlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import wto


def sample(url, key):
    exports = "AX6" in url
    return json.dumps({"Dataset": [
        {"IndicatorCode": "ITS_CS_AX6" if exports else "ITS_CS_AM6", "FrequencyCode": "A",
         "Year": year, "Unit": "Million US dollar", "ProductOrSectorCode": service,
         "ReportingEconomyCode": "124" if exports else code,
         "PartnerEconomyCode": code if exports else "124", "Value": 7 if exports else 8}
        for code in wto.CODES for year in range(2019, 2026) for service in wto.SECTORS
    ]})


class WtoTest(unittest.TestCase):
    def test_mirror_and_quota(self):
        requests = []
        sample_key = "example-private"
        def fetch(url, key):
            self.assertTrue(url.startswith(wto.WTO + "?"))
            self.assertNotIn(sample_key, url)
            self.assertEqual(key, sample_key)
            requests.append(url)
            return sample(url, key)
        data = wto.collect("wto", "2026-12-19", sample_key, fetch, requests.append)
        self.assertEqual(len(requests), 3)
        self.assertGreater(requests[1], 1)
        self.assertIn("r=124&p=840", requests[0])
        self.assertIn("p=124&", requests[-1])
        self.assertIn(["USA", "SD", 2025, 7, 8], data["rows"])
        self.assertNotIn(sample_key, json.dumps(data))

    def test_no_imputation_or_balancing(self):
        header = "DATAFLOW,REF_AREA,COUNTERPART_AREA,TRADE_FLOW,PRODUCT_TYPE,SERVICE,FREQ,UNIT_MEASURE,ADJUSTMENT,TIME_PERIOD,OBS_VALUE,OBS_STATUS,UNIT_MULT,CURRENCY\n"
        row = "OECD.SDD.TPS:DSD_BATIS@DF_BATIS(1.0),USA,CAN,M,S,SD,A,USD_EXC,N,2024,11774,A,6,USD\n"
        records = list(wto.extract_batis(header + row + row.replace(",A,6", ",I,6"), "M"))
        self.assertEqual(records, [("USA", "SD", "2024", "11774")])
        for bad in (row.replace(",N,", ",B,"), row.replace(",6,", ",3,"), row.replace("CAN", "GBR")):
            with self.assertRaises(ValueError):
                list(wto.extract_batis(header + bad, "M"))

    def test_invalid_wto_dimensions(self):
        for before, after in [("124", "840"), ("Million US dollar", "Euro"), ("AX6", "AM6")]:
            with self.assertRaises(ValueError):
                list(wto.extract_wto(sample("AX6", "").replace(before, after), "X"))

    def test_failures_keep_valid_edition_and_surface_receipt(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()) as logs:
            folder = Path(directory)
            first = "2026-12-10T00:00:00Z"
            retry = "2026-12-19T00:00:00Z"
            def run(fetch, token="sensitive", at=retry):
                return wto.refresh("wto", token, at, folder, fetch, lambda _: None)
            self.assertEqual(run(sample, at=first), "ok")
            path = folder / "mirror/wto.json"
            last_good = path.read_bytes()
            for code, status in [(401, "rejected"), (403, "rejected"), (429, "quota"), (500, "upstream")]:
                def refuse(url, key):
                    raise HTTPError(url, code, key, {}, None)
                self.assertEqual(run(refuse), status)
                record = json.loads((folder / "api-health.json").read_text())[0]
                self.assertEqual(record["lastSuccessAt"], first)
                self.assertEqual(record["checkedAt"], retry)
                self.assertEqual(record["status"], status)
                self.assertEqual(record["httpStatus"], code)
            self.assertEqual(run(lambda *_: "<html>"), "invalid")
            self.assertEqual(run(lambda *_: '{"Dataset":[]}'), "invalid")
            def corrupt(url, key):
                rows = json.loads(sample(url, key))["Dataset"]
                return json.dumps({"Dataset": rows + rows[:1]})
            self.assertEqual(run(corrupt), "invalid")
            self.assertEqual(run(sample, token=""), "missing")
            self.assertEqual(path.read_bytes(), last_good)
            self.assertNotIn("sensitive", logs.getvalue())
            self.assertNotIn("sensitive", (folder / "api-health.json").read_text())
            self.assertEqual(run(sample), "ok")

    def test_narrow_recovery_preserves_data_and_actual_queries(self):
        at = "2026-12-19T00:00:00Z"
        seen = []
        def split(url, key):
            seen.append(url)
            if "pc=SC,SD" in url:
                raise HTTPError(url, 500, key, {}, None)
            rows = json.loads(sample(url, key))["Dataset"]
            return json.dumps({"Dataset": [r for r in rows if "pc="+r["ProductOrSectorCode"] in url]})
        result = wto.collect("wto", at, "placeholder", split, seen.append)
        self.assertEqual(result["rows"], wto.collect("wto", at, "", sample, lambda _: None)["rows"])
        self.assertEqual(len(seen), 11)
        self.assertTrue(all(wait >= 1.25 for wait in seen[1::2]))
        self.assertEqual(result["queries"], [seen[i] for i in [2, 4, 8, 10]])
        self.assertNotIn("placeholder", json.dumps(result))

    def test_no_retry_on_auth_quota_or_retry_after(self):
        for status, headers in [(401,{}), (403,{}), (429,{}), (503,{"Retry-After":"120"}), (400,{})]:
            calls = []
            def fail(url, key):
                calls.append(url)
                raise HTTPError(url, status, "test", headers, None)
            with self.assertRaises(HTTPError):
                wto.collect("wto", "2026-12-19", "placeholder", fail, calls.append)
            self.assertEqual(len(calls), 1)

    def test_failed_part_not_published_and_no_raw_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()) as logs:
            def fail(url, key):
                if "AX6" in url:
                    return sample(url, key)
                if "pc=SC&" in url:
                    rows = json.loads(sample(url,key))["Dataset"]
                    return json.dumps({"Dataset":[r for r in rows if r["ProductOrSectorCode"]=="SC"]})
                raise HTTPError(url, 500, "private provider text", {}, None)
            folder = Path(directory)
            self.assertEqual(wto.refresh("wto","placeholder","2026-12-19",folder,fail,lambda _:None),"upstream")
            self.assertFalse((folder/"mirror/wto.json").exists())
            raw = (folder/"api-health.json").read_text()
            receipt = json.loads(raw)[0]
            self.assertEqual([receipt[k] for k in ("flow","stage","sector","requests")], ["M","request","SD",4])
            self.assertNotIn("private provider text", raw + logs.getvalue())
            self.assertNotIn("placeholder", raw + logs.getvalue())

    def test_machine_fields_and_flags(self):
        row = json.loads(sample("AX6", "unused"))["Dataset"][0]
        record = {k[:1].lower() + k[1:]: v for k,v in row.items()}
        def run(**fields):
            return list(wto.extract_wto(json.dumps({"dataset":[{**record, **fields}]}),"X"))
        self.assertEqual(len(run()), 1)
        self.assertEqual(run(valueFlagCode="E", flagCode="A"), [])
        self.assertEqual(run(flagCode="E", valueFlagCode="A"), [])
        with self.assertRaises(ValueError):
            run(Value=1)

    def test_split_form_and_fixed_origin(self):
        response = MagicMock(status=200, headers={})
        response.read.return_value = b'{}'
        original = wto.urls("wto",2025)[0]
        with patch.object(wto.urllib.request, "build_opener") as builder:
            op = builder.return_value.open
            op.return_value.__enter__.return_value = response
            wto.read(original, "test-marker")
            grouped = op.call_args.args[0]
            self.assertEqual(grouped.get_method(),"GET")
            self.assertIn("head=M",grouped.full_url)
            wto.read(original.replace("pc=SC,SD&","pc=SD&"), "test-marker")
            part = op.call_args.args[0]
            self.assertEqual((part.full_url,part.get_method()),(wto.WTO,"POST"))
            self.assertNotIn(b"test-marker",part.data)
            self.assertEqual(json.loads(part.data)["pc"],"SD")
            self.assertEqual(json.loads(part.data)["max"],1000)
            with self.assertRaises(ValueError):
                wto.read("https://example.org/","test-marker")

    def test_bounded_decoding_and_no_private_receipts(self):
        response = MagicMock(status=200, headers={"Content-Encoding":"gzip"})
        raw = sample("AX6", "unused").encode()
        response.read.return_value = gzip.compress(raw)
        self.assertEqual(wto.decode_response(response, "private-marker"), raw.decode())
        for payload, reason in [(gzip.compress(raw)[:-1], "compression"),
                                (gzip.compress(raw)*2, "compression"),
                                (gzip.compress(b"x"*(wto.LIMIT+1)), "size_limit"),
                                (gzip.compress(b"private-marker"), "private_field"),
                                (gzip.compress(bytes([255])), "utf8")]:
            response.read.return_value = payload
            with self.assertRaisesRegex(wto.ResponseIssue, reason):
                wto.decode_response(response, "private-marker")
        for headers, reason in [({"Content-Length":"2"}, "incomplete"), ({"Content-Range":"x"}, "incomplete"),
                                ({"Content-Encoding":"br"}, "encoding")]:
            response.headers = headers
            response.read.return_value = b"bad"
            with self.assertRaisesRegex(wto.ResponseIssue, reason):
                wto.decode_response(response, "private-marker")
        for status in (204, 206):
            response.status = status
            with self.assertRaises(HTTPError) as error:
                wto.decode_response(response, "private-marker")
            self.assertEqual(error.exception.code, status)
        with self.assertRaisesRegex(wto.ResponseIssue, "key_format"):
            wto.read(wto.urls("wto", 2025)[0], "private-marker\nheader")

    def test_identity_transfer_compressed_downloads_and_bom(self):
        response = MagicMock(status=200, headers={})
        text = sample("AX6", "unused")
        def zipped(*entries):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for name, body in entries:
                    archive.writestr(name, body)
            return buf.getvalue()
        for raw in (gzip.compress(text.encode()), zipped(("trade.json", text)), text.encode("utf-16")):
            response.read.return_value = raw
            decoded = wto.decode_response(response, "private-marker")
            self.assertEqual(decoded, text)
            self.assertTrue(list(wto.extract_wto(decoded, "X")))
        for raw in (zipped(("a.json", text), ("b.json", text)), zipped(("data.csv", text)),
                    zipped(("a.json", "x"*(wto.LIMIT+1))), zipped(("a.json", text))[:-8],
                    "private-marker".encode("utf-16"), gzip.compress(b"private-marker")):
            response.read.return_value = raw
            with self.assertRaises(wto.ResponseIssue):
                wto.decode_response(response, "private-marker")

    def test_bounded_deflate(self):
        response = MagicMock(status=200, headers={"Content-Type":"application/json"})
        text = sample("AX6", "unused")
        stream = zlib.compress(text.encode())
        for body in (stream,):
            response.read.return_value = body
            self.assertEqual(wto.decode_response(response, "private-marker"), text)
        for body in (stream[2:-5], stream[2:-4]*2, stream[:-1], stream*2,
                     zlib.compress(b"x"*(wto.LIMIT+1)), zlib.compress(b"private-marker")):
            response.read.return_value = body
            with self.assertRaises(wto.ResponseIssue):
                wto.decode_response(response, "private-marker")

    def test_non_utf8_ignored_labels_are_never_published(self):
        def fetch(url, token):
            raw = sample(url, token).replace('"Year":', '"PartnerEconomy":"Montréal", "Year":')
            response = MagicMock(status=200, headers={})
            response.read.return_value = raw.encode("iso-8859-1")
            text = wto.decode_response(response, token)
            self.assertEqual(text.encode("utf-8", errors="surrogateescape"), response.read.return_value)
            return text
        result = wto.collect("wto", "2026-12-19", "private-marker", fetch, lambda _: None)
        expected = wto.collect("wto", "2026-12-19", "private-marker", sample, lambda _: None)
        self.assertEqual(result, expected)
        self.assertNotIn("Montr", json.dumps(result))
        self.assertNotIn("private-marker", json.dumps(result))

    def test_non_ascii_names_and_consumed_fields_stop_collection(self):
        row = json.loads(sample("AX6", ""))["Dataset"][0]
        for name in [*row, "ValueFlagCode", "FlagCode", "Läbel"]:
            data = json.dumps({"Dataset":[{**row, name:"é"}]}, ensure_ascii=False)
            for encoding in ("iso-8859-1", "utf-8"):
                text = wto.decode_wto_text(data.encode(encoding))
                with self.assertRaisesRegex(wto.ResponseIssue, "non_ascii_"):
                    list(wto.extract_wto(text, "X"))
        with self.assertRaisesRegex(wto.ResponseIssue, "json"):
            list(wto.extract_wto(wto.decode_wto_text(b'{"Dataset": []\xff}'), "X"))

    def test_fixed_receipt_reasons_and_no_retries(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as logs:
            for error, status, reason in [(wto.ResponseIssue("private-marker"), "invalid", "unrecognised"),
                                          (wto.ResponseIssue("size_limit"), "invalid", "size_limit"),
                                          (wto.HTTPException("private-marker"), "upstream", "protocol")]:
                fetch = MagicMock(side_effect=error)
                self.assertEqual(wto.refresh("wto", "private-marker", "2026-12-19", Path(folder),
                                             fetch, lambda _: None), status)
                fetch.assert_called_once()
                raw = (Path(folder)/"api-health.json").read_text()
                self.assertNotIn("private-marker", raw + logs.getvalue())
                self.assertEqual(json.loads(raw)[0]["reason"], reason)

    def test_matching_diagnostics_never_publish_missing_pairs_or_provider_text_as_data(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as logs:
            def partial(url, key):
                values = json.loads(sample(url, key))
                if "AX6" in url:
                    for row in values["Dataset"]:
                        if row["PartnerEconomyCode"] == "840" and row["ProductOrSectorCode"] == "SC":
                            row["FlagCode"] = "provider-only"
                return json.dumps(values)
            self.assertEqual(wto.refresh("wto","private-marker","2026-12-19",Path(folder),partial,lambda _: None),"invalid")
            raw = (Path(folder)/"api-health.json").read_text()
            check, = json.loads(raw)
            self.assertEqual(check["reason"], "missing_series")
            self.assertEqual(check["coverage"]["missing"], ["USA-SC"])
            self.assertEqual(check["coverage"]["X"]["otherFlag"], 7)
            self.assertEqual(check["coverage"]["X"]["eligible"], 105)
            self.assertEqual(check["coverage"]["M"]["eligible"], 112)
            self.assertEqual(check["coverage"]["matched"], 105)
            self.assertEqual(check["coverage"]["latestYear"], 2025)
            self.assertNotIn("provider-only", raw + logs.getvalue())
            self.assertNotIn("private-marker", raw + logs.getvalue())
            self.assertFalse((Path(folder)/"mirror/wto.json").exists())

    def test_historical_wto_requires_reviewed_bilateral_coverage(self):
        # Reproduce the observed coverage, with synthetic values only.
        def history(url, key):
            exporting = "AX6" in url
            rows = []
            for record in json.loads(sample(url, key))["Dataset"]:
                if record["Year"] != 2021:
                    continue
                if exporting:
                    years = range(2005, 2022)
                elif record["ReportingEconomyCode"] == "484" and record["ProductOrSectorCode"] == "SC":
                    continue
                elif record["ReportingEconomyCode"] == "840":
                    years = range(2009, 2026)
                else:
                    years = range(2010, 2025)
                rows.extend(dict(record, Year=year) for year in years)
            return json.dumps({"Dataset": rows})

        def changed(flow, modify):
            def fetch(url, key):
                data = json.loads(history(url, key))
                if flow in url:
                    modify(data["Dataset"])
                return json.dumps(data)
            return fetch

        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as logs:
            root = Path(folder)
            def run(fetch):
                return wto.refresh("wto", "private-marker", "2026-12-24", root, fetch, lambda _: None)
            self.assertEqual(run(history), "ok")
            receipt, = json.loads((root / "api-health.json").read_text())
            self.assertTrue(receipt["coverage"]["historical"])
            self.assertEqual(receipt["coverage"]["missing"], ["MEX-SC"])
            self.assertEqual(receipt["coverage"]["latestYear"], 2021)
            path = root / "mirror/wto.json"
            saved = path.read_bytes()
            edition = json.loads(saved)
            self.assertTrue(edition["historical"])
            self.assertEqual(edition["count"], 182)
            self.assertNotIn("private-marker", logs.getvalue() + saved.decode())
            # One lost unmatched observation on either side also fails.
            for flow, index in [("AX6", 0), ("AM6", -1)]:
                self.assertEqual(run(changed(flow, lambda rows: rows.pop(index))), "invalid")
            # Same counts and years, but an existing bilateral pair was lost.
            self.assertEqual(run(changed("AM6", lambda rows: rows[0].update(Year=2008))), "invalid")
            self.assertEqual(json.loads((root / "api-health.json").read_text())[0]["reason"], "coverage_regression")
            self.assertEqual(path.read_bytes(), saved)
            # A full edition never silently becomes a historical edition.
            path.unlink()
            self.assertEqual(run(sample), "ok")
            previous = path.read_bytes()
            self.assertEqual(run(history), "invalid")
            self.assertEqual(path.read_bytes(), previous)

    def test_historical_baseline_does_not_excuse_other_failures(self):
        baseline = {"latestYear": 2021, "matched": 182, "missing": ["MEX-SC"],
                    "X": {"eligible": 272, "missing": []},
                    "M": {"eligible": 229, "missing": ["MEX-SC"]}}
        self.assertTrue(wto.historical_coverage(baseline))
        for change in ({"latestYear": 2020}, {"matched": 181},
                       {"missing": ["USA-SD"], "M": {"eligible": 229, "missing": ["USA-SD"]}},
                       {"X": {"eligible": 272, "missing": ["MEX-SC"]}}):
            self.assertFalse(wto.historical_coverage({**baseline, **change}))

    def test_batis_snapshot(self):
        data = json.loads((wto.WEB / "mirror/edition.json").read_text())
        self.assertEqual(data["source"], "batis")
        self.assertEqual(len(data["rows"]), data["count"])
        self.assertGreater(data["count"], 180)
        self.assertEqual(len({tuple(r[:3]) for r in data["rows"]}), data["count"])
