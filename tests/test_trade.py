import csv
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from products import PRODUCTS
from provinces import put
from markets import publish_markets


class TradeTests(unittest.TestCase):
    def test_monthly_products_and_nested_codes(self):
        edition=json.loads((ROOT/'data/edition.json').read_text())
        self.assertEqual(set(edition['products']),set(PRODUCTS))
        self.assertEqual(dict(PRODUCTS)['hs870380'][1][:4],PRODUCTS['hs8703'][1])
        groups=set()
        totals={}
        with gzip.open(ROOT/'data/exports.csv.gz','rt') as f:
            for r in csv.DictReader(f):
                k=r['product']
                groups.add(k)
                if k in ('hs870380','hs8703','hs87'):
                    totals[k]=totals.get(k,0)+int(r['domestic_export_cad'])
        self.assertEqual(groups,set(PRODUCTS))
        self.assertTrue(0<totals['hs870380']<totals['hs8703']<totals['hs87'])

    def test_market_links_are_published_peers_from_the_same_period(self):
        meta = {
            'months':['202501','202502','202601','202602'], 'end':'2026-02',
            'retrieved':'2026-03-09', 'countries':{'US':'United States'},
            'provinces':{'BC':'British Columbia','AB':'Alberta','ON':'Ontario','QC':'Quebec'},
            'products':{k:PRODUCTS[k] for k in ('softwood','wood','all')},
        }
        records = {
            ('BC','softwood'):{'202601':{'US':40}},
            ('AB','softwood'):{'202501':{'US':9000},'202601':{'US':10},'202602':{'US':2}},
            ('ON','softwood'):{'202501':{'US':7000}},
            ('QC','softwood'):{'202602':{'US':0}},
            ('BC','wood'):{'202601':{'US':58}},
            ('BC','all'):{'202601':{'US':82}},
        }
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            publish_markets(stage, meta, records)
            root = stage / 'markets'
            page = (root/'bc-softwood/index.html').read_text()
            self.assertIn('href="../ab-softwood/">Alberta</a> · CAD $12<',page)
            self.assertNotIn('on-softwood',page)
            self.assertNotIn('qc-softwood',page)
            self.assertNotIn('href="../bc-softwood/',page)
            self.assertIn('href="../bc-wood/',page)
            self.assertNotIn('href="../bc-all/',page)
            wider = (root/'bc-wood/index.html').read_text()
            self.assertIn('href="../bc-softwood/',wider)
            self.assertIn('href="../bc-all/',wider)
            self.assertIn('double count',wider)

    def test_missing_duplicate_and_wrong_units(self):
        row=dict(UOM='Dollars',SCALAR_FACTOR='millions',REF_DATE='2023',VALUE='0',STATUS='x')
        output={}
        put(output,'test',row)
        self.assertIsNone(output['test'][2023])
        with self.assertRaises(ValueError):
            put(output,'test',row)
        with self.assertRaises(ValueError):
            put(output,'other',dict(row,SCALAR_FACTOR='thousands'))

    def test_routes_are_directional(self):
        data=json.loads(gzip.decompress((ROOT/'data/interprovincial.json.gz').read_bytes()))
        self.assertNotIn('CA-real-1',data['totals'])
        self.assertNotIn('BC-BC-1',data['pairs'])
        self.assertNotEqual(data['pairs']['BC-AB-1'],data['pairs']['AB-BC-1'])
        self.assertEqual(len([k for k in data['pairs'] if k.endswith('-1')]),156)
        self.assertGreater(data['latest'],data['routeLatest'])
