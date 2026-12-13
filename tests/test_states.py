from pathlib import Path
import gzip
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import states


class StatesTests(unittest.TestCase):
    def setUp(self):
        self.path=ROOT/'data/states'
        self.meta=json.loads((self.path/'edition.json').read_text())

    def series(self,flow):
        return json.loads(gzip.decompress((self.path/(flow+'.json.gz')).read_bytes()))

    def test_coverage(self):
        self.assertEqual(len(self.meta['files']),30)
        self.assertEqual(self.meta['start'],'1990-01')
        self.assertGreaterEqual(self.meta['end'],'2026-10')
        self.assertEqual(self.meta['states']['MI'],'Michigan')
        self.assertEqual(self.meta['files']['NTNU-exports.json']['last'],110)
        self.assertEqual(self.meta['files']['NU-exports.json']['first'],111)
        self.assertGreaterEqual(self.meta['count'],14000000)

    def test_known_coordinate_and_flow(self):
        # First StatCan read 2026-12-13. Source is in CAD thousands.
        exp=self.series('ON-exports')
        imp=self.series('ON-imports')
        self.assertEqual(len(exp),22*53)
        self.assertEqual(len(imp[23]),self.meta['months'])
        self.assertEqual(exp[0][0],4301954)
        self.assertEqual(exp[23][0],1739067)
        self.assertEqual(imp[23][0],779295)
        self.assertNotEqual(exp[17*53+23][0],exp[23][0])

    def test_combined_northern_counts_stay_separate(self):
        combined=self.series('NTNU-imports')[0]
        split=self.series('NU-imports')[0]
        self.assertTrue(all(x is None for x in combined[111:]))
        self.assertTrue(all(x is None for x in split[:111]))
        self.assertIsNotNone(split[111])
