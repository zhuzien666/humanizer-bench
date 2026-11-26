"""Download only the two selected pinned detectors, never convert or publish."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from pathlib import Path
import shutil
import time
import urllib.request
from b4_common import AREA, provenance, read_json, ref, safe_error, sha, write_json


def transfer(url, path, *, expected_range=None):
    headers = {'User-Agent': 'humanizer-bench-local-research'}
    if expected_range:
        begin, end, size = expected_range
        headers['Range'] = f'bytes={begin}-{end}'
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as response, path.open('xb') as output:
        if expected_range and (response.status != 206 or response.headers.get('Content-Range') != f'bytes {begin}-{end}/{size}'):
            raise ValueError('Server did not honor the exact pinned HTTP range')
        shutil.copyfileobj(response, output, length=1024 ** 2)


def download(role, spec):
    started = time.perf_counter()
    directory = AREA / 'models' / role
    directory.mkdir(parents=True, exist_ok=True)
    downloaded = []
    for item in spec['files']:
        name = item['filename']
        if name == '.gitattributes':
            continue
        if '/' in name:
            raise ValueError('Unexpected nested selected-model asset')
        path = directory / name
        url = f'https://huggingface.co/{spec["model_id"]}/resolve/{spec["revision"]}/{name}'
        if item['bytes'] > 16 * 1024 ** 2:
            scratch = AREA / 'models/download_ranges' / role
            scratch.mkdir(parents=True, exist_ok=True)
            def fetch_range(begin):
                end = min(item['bytes'], begin + 64 * 1024 ** 2) - 1
                chunk = scratch / f'{begin:012d}-{end:012d}.part'
                transfer(url + f'?download=true&range_start={begin}', chunk,
                         expected_range=(begin, end, item['bytes']))
                if chunk.stat().st_size != end - begin + 1:
                    raise ValueError('Partial range size mismatch')
                print(role, name, begin, 'downloaded', flush=True)
                return begin, chunk
            with ThreadPoolExecutor(max_workers=4) as executor:
                parts = list(executor.map(fetch_range, range(0, item['bytes'], 64 * 1024 ** 2)))
            with path.open('xb') as output:
                for begin, chunk in sorted(parts):
                    with chunk.open('rb') as source:
                        shutil.copyfileobj(source, output, length=8 * 1024 ** 2)
        else:
            transfer(url, path)
        digest = sha(path)
        if path.stat().st_size != item['bytes']:
            raise ValueError('Asset byte count mismatch')
        if item['sha256']:
            if digest != item['sha256']:
                raise ValueError('Pinned LFS SHA256 mismatch')
        else:
            data = path.read_bytes()
            blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
            if blob != item['git_blob_id']:
                raise ValueError('Pinned Git blob mismatch')
        downloaded.append({**ref(path), 'bytes': item['bytes']})
    return {'role': role, 'model_id': spec['model_id'], 'revision': spec['revision'],
            'files': downloaded, 'wall_clock_seconds': time.perf_counter() - started}


def main():
    started = time.perf_counter()
    catalog = read_json(AREA / 'model_catalog.json')
    specs = {role: catalog['models'][role] for role in ('radar', 'desklib')}
    needed = sum(f['bytes'] for spec in specs.values() for f in spec['files'])
    if shutil.disk_usage(AREA).free < 2 * needed + 4 * 1024 ** 3:
        raise ValueError('Insufficient disk headroom for verified pinned downloads')
    report = {**provenance('pinned_batch4_detector_download'), 'status': 'running',
              'source_catalog': ref(AREA / 'model_catalog.json'), 'actual_corpus_size': 0,
              'models': [], 'automatic_safetensors_conversion': False,
              'scope': 'Public exact-revision files only; no remote code, model conversion, Hub PR or authentication.'}
    target = AREA / 'download_manifest.json'
    write_json(target, report)
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(download, role, spec) for role, spec in specs.items()]
            for future in as_completed(futures):
                report['models'].append(future.result())
                write_json(target, report, exclusive=False)
        report['status'] = 'completed'
    except BaseException as error:
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        report['wall_clock_seconds'] = time.perf_counter() - started
        write_json(target, report, exclusive=False)


if __name__ == '__main__':
    main()
