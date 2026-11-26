"""Eight checked HTTP ranges, one final frozen SHA256; retain download failures."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import shutil
import time
import urllib.request
from expansion_common import OUT, provenance, read_json, ref, safe_error, sha, write_json


def main():
    started = time.perf_counter()
    catalog = read_json(OUT / 'preflight/model_catalog.json')
    spec = next(s for s in catalog['candidates'] if s['role'] == 'third_generator')
    weight = next(f for f in spec['files'] if f['filename'] == 'model.safetensors')
    size = weight['size']
    directory = OUT / 'models/gemma_download_ranges'
    directory.mkdir(exist_ok=True)
    target = OUT / 'models/third_generator/model.safetensors'
    receipt = OUT / 'gemma_smoke/download_receipt_parallel.json'
    report = {**provenance('same_revision_parallel_range_download'), 'status': 'running',
              'model_id': spec['model_id'], 'revision': spec['revision'], 'actual_corpus_size': 0,
              'detectors': [], 'attacks': [], 'concurrent_requests': 8, 'chunk_bytes': 64 * 1024 ** 2,
              'previous_attempt': ref(OUT / 'gemma_smoke/download_receipt.json'),
              'diagnostic': ref(OUT / 'gemma_smoke/range_diagnostic.json'), 'ranges': [], 'files': [],
              'technical_change': 'Download transport only. First attempt deliberately interrupted for low throughput, retained as failed. Hub client removed its incomplete scratch file on KeyboardInterrupt. No prior model inference, pin, prompt, task, seed or model asset changed.'}
    write_json(receipt, report)

    def fetch(begin):
        end = min(size, begin + report['chunk_bytes']) - 1
        part = directory / f'{begin:012d}-{end:012d}.part'
        clock = time.perf_counter()
        url = (f'https://huggingface.co/{spec["model_id"]}/resolve/{spec["revision"]}/model.safetensors'
               f'?download=true&range_start={begin}')
        request = urllib.request.Request(url, headers={'Range': f'bytes={begin}-{end}'})
        with urllib.request.urlopen(request, timeout=90) as response, part.open('xb') as output:
            expected = f'bytes {begin}-{end}/{size}'
            if response.status != 206 or response.headers.get('Content-Range') != expected:
                raise ValueError('Server did not honor the exact requested range')
            shutil.copyfileobj(response, output, length=1024 ** 2)
        if part.stat().st_size != end - begin + 1:
            raise ValueError('Range size mismatch')
        return {'begin': begin, 'end_inclusive': end, **ref(part), 'bytes': part.stat().st_size,
                'wall_clock_seconds': time.perf_counter() - clock}

    try:
        if target.exists() or shutil.disk_usage(OUT).free < 2 * size + 3 * 1024 ** 3:
            raise ValueError('Existing target or insufficient assembly headroom')
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(fetch, begin) for begin in range(0, size, report['chunk_bytes'])]
            for future in as_completed(futures):
                report['ranges'].append(future.result())
                write_json(receipt, report, exclusive=False)
                print(len(report['ranges']), 'ranges verified', flush=True)
        parts = sorted(report['ranges'], key=lambda r: r['begin'])
        if sum(p['bytes'] for p in parts) != size:
            raise ValueError('Range coverage differs from frozen file size')
        assembled = directory / 'model.assembled.part'
        with assembled.open('xb') as output:
            for part in parts:
                with (OUT.parents[1] / part['path']).open('rb') as source:
                    shutil.copyfileobj(source, output, length=8 * 1024 ** 2)
        if assembled.stat().st_size != size or sha(assembled) != weight['lfs_sha256']:
            raise ValueError('Complete pinned weight SHA256/size mismatch')
        os.link(assembled, target)  # Exclusive destination, no overwrite of any existing asset.
        report.update(status='completed', files=[{**ref(target), 'bytes': size}])
    except BaseException as error:
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        report['wall_clock_seconds'] = time.perf_counter() - started
        write_json(receipt, report, exclusive=False)


if __name__ == '__main__':
    main()
