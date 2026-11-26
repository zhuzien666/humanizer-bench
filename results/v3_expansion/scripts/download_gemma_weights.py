"""Fetch only the approved Gemma weight at the already frozen revision."""
import os
from pathlib import Path
import shutil
import time
from expansion_common import OUT, provenance, read_json, ref, safe_error, sha, write_json

for key, value in {
    'HF_HUB_CACHE': str(OUT / 'models/.hub_cache'),
    'HF_XET_CACHE': str(OUT / 'models/.xet_cache'),
    'HF_HUB_DISABLE_TELEMETRY': '1', 'HF_HUB_DISABLE_XET': '1',
}.items():
    os.environ[key] = value


def main():
    from huggingface_hub import hf_hub_download
    started = time.perf_counter()
    spec = next(s for s in read_json(OUT / 'preflight/model_catalog.json')['candidates']
                if s['role'] == 'third_generator')
    weights = [f for f in spec['files'] if f['filename'].endswith('.safetensors')]
    directory = OUT / 'models/third_generator'
    report = {**provenance('approved_pinned_gemma_weight_download'), 'status': 'running',
              'model_id': spec['model_id'], 'revision': spec['revision'],
              'source_catalog': ref(OUT / 'preflight/model_catalog.json'),
              'actual_corpus_size': 0, 'detectors': [], 'attacks': [], 'files': []}
    receipt = OUT / 'gemma_smoke/download_receipt.json'
    write_json(receipt, report)
    try:
        if spec.get('gated') or spec.get('private') or not weights:
            raise ValueError('Only the approved public pinned weights are permitted')
        needed = sum(f['size'] for f in weights)
        report['available_disk_bytes_before'] = shutil.disk_usage(OUT).free
        if report['available_disk_bytes_before'] < needed + 4 * 1024 ** 3:
            raise ValueError('Insufficient disk headroom')
        for item in weights:
            if (directory / item['filename']).exists():
                raise FileExistsError('Never overwrite an existing model asset')
            path = Path(hf_hub_download(spec['model_id'], filename=item['filename'],
                                       revision=spec['revision'], local_dir=directory, token=False))
            if path.stat().st_size != item['size'] or sha(path) != item['lfs_sha256']:
                raise ValueError('Frozen weight size/SHA256 mismatch')
            report['files'].append({**ref(path), 'bytes': path.stat().st_size})
        report['status'] = 'completed'
    except BaseException as error:
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        report['wall_clock_seconds'] = time.perf_counter() - started
        write_json(receipt, report, exclusive=False)


if __name__ == '__main__':
    main()
