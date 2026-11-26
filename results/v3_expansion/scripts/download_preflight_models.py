"""Download pinned public assets into the expansion tree, not the shared cache."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import shutil
import time
from expansion_common import OUT, read_json, provenance, ref, safe_error, sha, write_json

for key, value in {
    'HF_HUB_CACHE': str(OUT / 'models/.hub_cache'),
    'HF_XET_CACHE': str(OUT / 'models/.xet_cache'),
    'HF_HUB_DISABLE_TELEMETRY': '1', 'HF_HUB_DISABLE_XET': '1',
    'DISABLE_SAFETENSORS_CONVERSION': '1',
}.items():
    os.environ[key] = value


def wanted(role, filename):
    if filename in ('README.md', 'LICENSE', 'LICENSE.txt'):
        return True
    if role == 'semantic_encoder':
        return filename in ('config.json', 'model.safetensors', 'tokenizer.json', 'tokenizer_config.json',
                            'special_tokens_map.json', 'vocab.txt', 'sentence_bert_config.json', '1_Pooling/config.json')
    if '/' in filename:
        return False
    if filename.endswith('.safetensors'):
        return role != 'third_generator'
    return filename.endswith(('.json', '.model', '.txt'))


def download(spec):
    from huggingface_hub import hf_hub_download
    clock = time.perf_counter()
    directory = OUT / 'models' / spec['role']
    directory.mkdir(parents=True, exist_ok=True)
    files = []
    for item in spec['files']:
        name = item['filename']
        if not wanted(spec['role'], name):
            continue
        path = Path(hf_hub_download(spec['model_id'], filename=name, revision=spec['revision'],
                                    local_dir=directory, token=False))
        digest = sha(path)
        if item['size'] is not None and path.stat().st_size != item['size']:
            raise ValueError('Downloaded size differs: ' + spec['role'] + '/' + name)
        if item['lfs_sha256'] and digest != item['lfs_sha256']:
            raise ValueError('Downloaded SHA256 differs: ' + spec['role'] + '/' + name)
        if not item['lfs_sha256'] and item['git_blob_id']:
            content = path.read_bytes()
            git_blob = hashlib.sha1(b'blob ' + str(len(content)).encode() + b'\0' + content).hexdigest()
            if git_blob != item['git_blob_id']:
                raise ValueError('Downloaded Git blob differs: ' + spec['role'] + '/' + name)
        files.append({**ref(path), 'bytes': path.stat().st_size})
    return {'role': spec['role'], 'model_id': spec['model_id'], 'revision': spec['revision'],
            'local_directory': directory.relative_to(OUT.parents[1]).as_posix(), 'files': files,
            'weights_downloaded': spec['role'] != 'third_generator',
            'wall_clock_seconds': time.perf_counter() - clock}


def main():
    clock = time.perf_counter()
    report = {**provenance('pinned_public_model_asset_download'), 'status': 'running', 'models': [],
              'actual_corpus_size': 0, 'detectors': [], 'attacks': [],
              'source_catalog': ref(OUT / 'preflight/model_catalog.json')}
    target = OUT / 'preflight/download_manifest.json'
    write_json(target, report)
    try:
        specs = read_json(OUT / 'preflight/model_catalog.json')['candidates']
        if any(s.get('status') == 'failed' or s.get('gated') or s.get('private') for s in specs):
            raise ValueError('Stop on unavailable or gated model instead of accepting terms or changing identity')
        needed = sum(f['size'] or 0 for s in specs for f in s['files'] if wanted(s['role'], f['filename']))
        free = shutil.disk_usage(OUT).free
        if free < needed + 4 * 1024 ** 3:
            raise ValueError('Insufficient disk headroom for pinned preflight models')
        report.update(planned_download_bytes=needed, available_disk_bytes_before=free)
        with ThreadPoolExecutor(max_workers=4) as executor:
            for item in executor.map(download, specs):
                report['models'].append(item)
                write_json(target, report, exclusive=False)
        report['status'] = 'completed'
    except Exception as error:
        report.update(status='failed', error=safe_error(error))
        raise
    finally:
        report['wall_clock_seconds'] = time.perf_counter() - clock
        write_json(target, report, exclusive=False)
    print('Pinned public assets verified; Gemma weights deliberately deferred')


if __name__ == '__main__':
    main()
