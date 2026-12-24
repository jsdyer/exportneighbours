import gzip
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from snapshot import archive


class SnapshotTests(unittest.TestCase):
    def test_revisions_and_date_only_checks(self):
        with TemporaryDirectory() as folder:
            saved, latest = Path(folder) / 'saved', Path(folder) / 'latest'
            for path, day in [(saved, '2026-12-12'), (latest, '2026-12-24')]:
                path.mkdir()
                document = json.dumps({'retrieved': day, 'value': 1}).encode()
                (path / 'edition.json').write_bytes(document)
                (path / 'interprovincial.json.gz').write_bytes(gzip.compress(document))
                (path / 'exports.csv.gz').write_bytes(gzip.compress(b'1'))
            self.assertFalse(archive(saved, latest))
            for name in ['interprovincial.json.gz', 'exports.csv.gz', 'edition.json']:
                changed = b'2' if name == 'exports.csv.gz' else b'{"retrieved":"2026-12-24","value":2}'
                (latest / name).write_bytes(gzip.compress(changed) if name.endswith('.gz') else changed)
                self.assertTrue(archive(saved, latest))
                self.assertFalse(archive(saved, latest))
