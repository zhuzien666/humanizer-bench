"""Inventory cached models read-only; pin public candidate metadata, no inference."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen
from expansion_common import OUT, provenance, read_json, safe_error, write_json

PUBLIC = {
    'third_generator': 'mlx-community/gemma-2-9b-it-4bit',
    'strong_rewriter': 'mlx-community/Meta-Llama-3.1-8B-Instruct-4bit',
    'semantic_encoder': 'sentence-transformers/all-MiniLM-L6-v2',
    'fluency_reference': 'EleutherAI/pythia-160m-deduped',
}


def fetch(role_model):
    role, model = role_model
    url = 'https://huggingface.co/api/models/' + model + '?blobs=true'
    try:
        with urlopen(Request(url, headers={'User-Agent': 'humanizer-bench-local-preflight'}), timeout=60) as response:
            data = json.load(response)
        revision = data['sha']
        files = [{'filename': f['rfilename'], 'size': f.get('size'), 'lfs_sha256': f.get('lfs', {}).get('sha256'),
                  'git_blob_id': f.get('blobId')} for f in data['siblings']]
        weights = [f for f in files if f['filename'].endswith('.safetensors') and '/' not in f['filename']]
        config_url = 'https://huggingface.co/' + model + '/resolve/' + revision + '/config.json'
        with urlopen(Request(config_url), timeout=60) as response:
            config = json.load(response)
        return {'role': role, 'model_id': model, 'revision': revision, 'gated': data.get('gated'),
                'private': data.get('private'), 'license': data.get('cardData', {}).get('license'),
                'files': files, 'safetensors_bytes': sum(f['size'] or 0 for f in weights),
                'config': {k: config.get(k) for k in ('model_type', 'architectures', 'max_position_embeddings', 'hidden_size', 'num_hidden_layers', 'quantization')},
                'metadata_url': url, 'model_card_url': 'https://huggingface.co/' + model + '/blob/' + revision + '/README.md',
                'availability': 'public metadata and pinned config downloaded without credentials',
                'weight_download_status': 'not downloaded by metadata catalog', 'queried_at_utc': datetime.now(timezone.utc).isoformat()}
    except Exception as error:
        return {'role': role, 'model_id': model, 'status': 'failed', 'error': safe_error(error), 'metadata_url': url}


def main():
    clock = time.perf_counter()
    cached = []
    base = Path.home() / '.cache/huggingface/hub'
    for directory in sorted(base.glob('models--*')):
        model = directory.name.removeprefix('models--').replace('--', '/')
        for snapshot in sorted((directory / 'snapshots').glob('*')):
            files = [p for p in snapshot.rglob('*') if p.is_file()]
            cached.append({'model_id': model, 'revision': snapshot.name, 'file_count': len(files),
                           'bytes': sum(p.stat().st_size for p in files),
                           'weight_files': [p.relative_to(snapshot).as_posix() for p in files if p.suffix in ('.safetensors', '.bin')],
                           'location': 'existing HuggingFace Hub cache, read only'})
    with ThreadPoolExecutor(max_workers=4) as executor:
        candidates = list(executor.map(fetch, PUBLIC.items()))
    report = {**provenance('local_model_inventory_and_public_revision_catalog'), 'status': 'completed',
              'cached_snapshots': cached, 'candidates': candidates, 'actual_corpus_size': 0,
              'detectors': [], 'attacks': [], 'scope': 'No inference, weight conversion, license-gate acceptance or paid endpoint. Public model metadata/config only; download weights separately and verify immutable hashes before pilot.',
              'wall_clock_seconds': time.perf_counter() - clock}
    write_json(OUT / 'preflight/model_catalog.json', report)
    for item in candidates:
        print(item['role'], item['model_id'], item.get('revision'), item.get('safetensors_bytes'), item.get('gated'), item.get('error'))


if __name__ == '__main__':
    main()
