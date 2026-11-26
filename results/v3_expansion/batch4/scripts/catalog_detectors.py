"""Pin public model/source metadata before developer-only scoring."""
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request
from b4_common import ROOT, AREA, provenance, ref, read_json, write_json, safe_error


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'humanizer-bench-local-research'}), timeout=60) as response:
        return response.read()


def main():
    started = time.perf_counter()
    models = {}
    for role, model_id in (
        ('radar', 'TrustSafeAI/RADAR-Vicuna-7B'),
        ('desklib', 'desklib/ai-text-detector-v1.01'),
        ('binoculars_observer', 'tiiuae/falcon-7b'),
        ('binoculars_performer', 'tiiuae/falcon-7b-instruct')):
        metadata = json.loads(fetch('https://huggingface.co/api/models/' + model_id + '?blobs=true'))
        revision = metadata['sha']
        files = []
        for item in metadata['siblings']:
            lfs = item.get('lfs') or {}
            files.append({'filename': item['rfilename'], 'bytes': item.get('size'),
                          'sha256': lfs.get('sha256'), 'git_blob_id': item.get('blobId')})
        models[role] = {'model_id': model_id, 'revision': revision, 'gated': metadata.get('gated'),
                        'private': metadata.get('private'), 'files': files,
                        'declared_license': (metadata.get('cardData') or {}).get('license')}
        for name in ('README.md', 'config.json'):
            data = fetch(f'https://huggingface.co/{model_id}/resolve/{revision}/{name}')
            path = AREA / 'references' / (role + '_' + name)
            with path.open('xb') as stream:
                stream.write(data)
            models[role][name] = ref(path)
    queries = []
    for params in ({'search': 'falcon-7b', 'filter': 'mlx', 'limit': 100},
                   {'search': 'falcon-7b', 'author': 'mlx-community', 'limit': 100},
                   {'search': 'binoculars', 'filter': 'mlx', 'limit': 100}):
        url = 'https://huggingface.co/api/models?' + urllib.parse.urlencode(params)
        matches = json.loads(fetch(url))
        queries.append({'url': url, 'query': params, 'model_ids': [r['id'] for r in matches]})
    space = json.loads(fetch('https://huggingface.co/api/spaces/TrustSafeAI/RADAR-AI-Text-Detector'))
    space_files = [item['rfilename'] for item in space['siblings']]
    space_sources = []
    for name in space_files:
        if name.endswith('.py'):
            path = AREA / 'references' / ('radar_space_' + name.replace('/', '_'))
            with path.open('xb') as stream:
                stream.write(fetch(f'https://huggingface.co/spaces/TrustSafeAI/RADAR-AI-Text-Detector/resolve/{space["sha"]}/{name}'))
            space_sources.append(ref(path))
    commit = json.loads(fetch('https://api.github.com/repos/ahans30/Binoculars/commits/main'))['sha']
    binocular_sources = []
    for name in ('detector.py', 'metrics.py', 'utils.py'):
        path = AREA / 'references' / ('binoculars_' + name)
        with path.open('xb') as stream:
            stream.write(fetch(f'https://raw.githubusercontent.com/ahans30/Binoculars/{commit}/binoculars/{name}'))
        binocular_sources.append(ref(path))
    model_directory = ROOT / '.venv/lib/python3.12/site-packages/mlx_lm/models'
    report = {**provenance('batch4_public_detector_catalog_before_any_new_scores'), 'status': 'completed',
              'models': models, 'queries': queries,
              'radar_official_space': {'revision': space['sha'], 'sources': space_sources},
              'binoculars_author_implementation': {'revision': commit, 'sources': binocular_sources},
              'installed_mlx_lm': {'version': '0.32.2', 'classic_falcon_module_present': (model_directory / 'falcon.py').is_file(),
                                   'falcon_related_modules': [p.name for p in model_directory.glob('*falcon*')]},
              'actual_corpus_size': 0, 'test_scoring_authorized': False,
              'wall_clock_seconds': time.perf_counter() - started}
    write_json(AREA / 'model_catalog.json', report)
    print('Frozen revisions', {k: v['revision'] for k, v in models.items()})
    print('MLX Falcon searches', queries)


if __name__ == '__main__':
    main()
