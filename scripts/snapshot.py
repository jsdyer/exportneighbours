"""Save changed trade values or classifications after a successful deployment."""
import gzip
import json
from pathlib import Path
import shutil


def contents(folder):
    details = json.loads((folder / 'edition.json').read_bytes())
    annual = json.loads(gzip.decompress((folder / 'interprovincial.json.gz').read_bytes()))
    for document in (details, annual):
        document.pop('retrieved')
    return details, annual, gzip.decompress((folder / 'exports.csv.gz').read_bytes())


def archive(current, checked):
    if contents(current) == contents(checked):
        return False
    for name in ('edition.json', 'exports.csv.gz', 'interprovincial.json.gz'):
        shutil.copyfile(checked / name, current / name)
    return True


if __name__ == '__main__':
    print('New trade edition' if archive(Path('data'), Path('checked-trade')) else 'Unchanged trade values')
