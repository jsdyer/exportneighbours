"""Collect monthly provincial merchandise trade with US states. No keys required."""
import argparse
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = 'https://www150.statcan.gc.ca/n1/tbl/csv/12100099-eng.zip'
AGENT = 'CoolCode/1.0 (+https://coolcode.ca/exportneighbours/)'
METADATA = 'https://www150.statcan.gc.ca/t1/wds/rest/getCubeMetadata'
AREAS = 'CA NL PE NS NB QC ON MB SK AB BC YT NTNU NT NU'.split()
STATES = ('US AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT '
          'NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY OT').split()
FLOWS = ['exports', 'imports']


def dimensions(metadata):
    cube = metadata[0]['object']
    if metadata[0]['status'] != 'SUCCESS' or cube['productId'] != '12100099' or cube['cubeStartDate'] != '1990-01-01':
        raise ValueError('Unexpected StatCan cube or start date')
    labels = []
    for dimension, size in zip(cube['dimension'], [len(AREAS), 4, len(STATES), 22], strict=True):
        members = sorted(dimension['member'], key=lambda x: x['memberId'])
        if [item['memberId'] for item in members] != list(range(1, size+1)):
            raise ValueError('Changed dimension members')
        labels.append([item['memberNameEn'] for item in members])
    places, directions, partners, products = labels
    if (places[6], directions[1], directions[3], partners[23], products[17][:4]) != (
            'Ontario', 'Domestic exports', 'Total imports', 'Michigan', 'XVII'):
        raise ValueError('Changed coordinate labels')
    end = date.fromisoformat(cube['cubeEndDate'])
    return dict(start='1990-01', end=end.strftime('%Y-%m'), months=(end.year-1990)*12+end.month,
                released=cube['releaseTime'][:10], checked=date.today().isoformat(),
                source=ARCHIVE, areas=dict(zip(AREAS, places)), states=dict(zip(STATES, partners)),
                products=products)


def catalogue():
    req = Request(METADATA, data=b'[{"productId":12100099}]', headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':AGENT})
    with urlopen(req, timeout=45) as response:
        return json.load(response)


def extract(archive, work, months):
    """Stream 3+ GB through the system unzip reader. It checks the CRC before returning."""
    binary = work/'read-states'
    subprocess.run(['g++','-O3','-std=c++17',str(ROOT/'scripts/states.cpp'),'-o',str(binary)],check=True)
    with subprocess.Popen(['unzip','-p',str(archive.resolve()),'12100099.csv'], stdout=subprocess.PIPE) as stream:
        try:
            result = subprocess.run([str(binary.resolve()),str(months)],stdin=stream.stdout,
                                    cwd=work, capture_output=True, text=True)
        finally:
            stream.stdout.close()
        if result.returncode or stream.wait():
            raise ValueError('Invalid or incomplete state archive. '+result.stderr[:160])
    return result.stdout


def package(work, meta, stats, target):
    """One browser file per flow and geography, with nulls preserved."""
    lines, observed, unavailable = map(int, stats.split())
    if lines < 15000000 or observed < 13000000:
        raise ValueError('Incomplete monthly table')
    meta.update(count=observed, suppressedOrBlank=unavailable, files={})
    target.mkdir(exist_ok=True)
    for code in AREAS:
        for flow in FLOWS:
            i = AREAS.index(code)*2 + FLOWS.index(flow)
            raw = (work/f'{i}.json').read_bytes()
            # Check all-goods US totals and the number of complete series.
            total = json.loads(raw[1:raw.index(b']')+1])
            if len(total) != meta['months'] or raw.count(b'[') != 1+len(STATES)*len(meta['products']):
                raise ValueError(f'Invalid shape: {code} {flow}')
            valid = [i for i,n in enumerate(total) if n is not None]
            if not valid or (code!='NTNU' and valid[-1]!=meta['months']-1):
                raise ValueError(f'Coverage missing: {code} {flow}')
            name = f'{code}-{flow}.json'
            meta['files'][name] = dict(first=valid[0], last=valid[-1],sha256=hashlib.sha256(raw).hexdigest())
            (target/(name+'.gz')).write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
    (target/'edition.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')


def refresh(folder, archive=None):
    meta = dimensions(catalogue())
    edition = folder/'edition.json'
    if edition.exists():
        previous = json.loads(edition.read_text())
        if any(meta[k]!=previous[k] for k in ('areas','states','products')):
            raise ValueError('Dimension labels changed. Review the coordinate mappings.')
        if meta['end'] < previous['end'] or meta['released'] < previous['released']:
            raise ValueError('Source coverage regressed')
        if not archive and meta['released']==previous['released'] and meta['end']==previous['end']:
            previous['checked'] = meta['checked']
            edition.write_text(json.dumps(previous,ensure_ascii=False,indent=2)+'\n')
            return
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if not archive:
            archive = work/'12100099.zip'
            req = Request(ARCHIVE,headers={'User-Agent':AGENT, 'Accept':'application/zip'})
            with urlopen(req, timeout=180) as response, archive.open('wb') as output:
                while chunk := response.read(1024*1024):
                    if output.tell()+len(chunk) > 450000000:
                        raise ValueError('Table exceeds archive size budget')
                    output.write(chunk)
        stats = extract(archive,work,meta['months'])
        package(work,meta,stats,work/'edition')
        shutil.copytree(work/'edition',folder,dirs_exist_ok=True)


def publish(data,stage):
    source = data/'states'
    target = stage/'states'
    meta = json.loads((source/'edition.json').read_text())
    if len(meta['files'])!=len(AREAS)*2:
        raise ValueError('Incomplete province coverage')
    for code in AREAS:
        for flow in FLOWS:
            name=f'{code}-{flow}.json'
            payload = gzip.decompress((source/(name+'.gz')).read_bytes())
            if hashlib.sha256(payload).hexdigest() != meta['files'][name]['sha256']:
                raise ValueError('Snapshot does not match its catalogue')
            (target/name).write_bytes(payload)
    shutil.copyfile(source/'edition.json',target/'edition.json')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,help='Local 12100099-eng.zip matching the published release')
    refresh(ROOT/'data/states',parser.parse_args().archive)
