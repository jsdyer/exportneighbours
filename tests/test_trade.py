import csv
import gzip
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from products import PRODUCTS
from provinces import put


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
