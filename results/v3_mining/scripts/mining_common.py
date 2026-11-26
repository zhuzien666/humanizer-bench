"""Archive-only helpers. Standard library plus the repository's stdlib metrics."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
import hashlib
import importlib.abc
import importlib.metadata
import json
import math
from pathlib import Path
import random
import socket
from statistics import NormalDist
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/v3_mining'
BUNDLE = ROOT / 'results/portable/20261121-200424-844356/humanizer-essay-demo.zip'
PREFIX = 'humanizer-essay-demo/'
sys.path.insert(0, str(ROOT))
from humanizer_bench.metrics import accuracy, false_positive_rate, recall, roc_auc, bootstrap_ci_diff

GUARD = {'model_import_attempts': 0, 'network_attempts': 0}
BLOCKED = {'torch', 'transformers', 'datasets', 'mlx', 'mlx_lm', 'huggingface_hub', 'sentence_transformers'}


class NoModels(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in BLOCKED:
            GUARD['model_import_attempts'] += 1
            raise RuntimeError('Model import forbidden during archive mining')


def no_network(*args, **kwargs):
    GUARD['network_attempts'] += 1
    raise RuntimeError('Network forbidden during archive mining')


sys.meta_path.insert(0, NoModels())
socket.socket.connect = no_network
socket.socket.connect_ex = no_network
socket.create_connection = no_network


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    return sha_bytes(Path(path).read_bytes())


def relative(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def ref(path):
    return {'path': relative(path), 'sha256': sha(path)}


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def distribution(values):
    ordered = sorted(values)
    if not ordered:
        return {'n': 0, 'min': None, 'q1': None, 'median': None, 'q3': None, 'iqr': None, 'max': None}
    def quantile(p):
        at = (len(ordered) - 1) * p
        lo, hi = math.floor(at), math.ceil(at)
        return ordered[lo] + (at - lo) * (ordered[hi] - ordered[lo])
    q1, median, q3 = (quantile(p) for p in (.25, .5, .75))
    return {'n': len(ordered), 'min': ordered[0], 'q1': q1, 'median': median,
            'q3': q3, 'iqr': q3 - q1, 'max': ordered[-1]}


def rate(successes, n):
    if not n:
        return {'numerator': successes, 'denominator': 0, 'estimate': None, 'wilson_95': None}
    if not 0 <= successes <= n:
        raise ValueError('Invalid binomial count')
    z = NormalDist().inv_cdf(.975)
    p, z2 = successes / n, z * z
    center = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return {'numerator': successes, 'denominator': n, 'estimate': p,
            'wilson_95': [0.0 if successes == 0 else max(0., center - half),
                          1.0 if successes == n else min(1., center + half)]}


def aggregate(chunks, strategy):
    if not chunks:
        raise ValueError('Empty chunk sequence')
    values = [c['score'] for c in chunks]
    if strategy == 'first_chunk_only':
        return values[0]
    if strategy == 'max_chunk':
        return max(values)
    if strategy == 'min_chunk':
        return min(values)
    if strategy != 'char_weighted_mean':
        raise ValueError('Unknown aggregation strategy')
    score = math.fsum((c['end'] - c['start']) * c['score'] for c in chunks) / sum(c['end'] - c['start'] for c in chunks)
    if score == .5 and not all(v == .5 for v in values):
        score = math.nextafter(.5, 0.)
    return score


def metric_values(labels, scores):
    pred = [int(s > .5) for s in scores]
    return {'accuracy': accuracy(labels, pred), 'fpr': false_positive_rate(labels, pred),
            'recall': recall(labels, pred), 'auc': roc_auc(labels, scores),
            'abstention_rate': sum(s == .5 for s in scores) / len(scores)}


def bootstrap_metrics(labels, scores, baseline=None):
    """Shared label-stratified indices, same draw order/percentiles as core metrics."""
    groups = [[i for i, y in enumerate(labels) if y == label] for label in dict.fromkeys(labels)]
    rng, draws = random.Random(0), defaultdict(list)
    for _ in range(4000):
        indices = [g[rng.randrange(len(g))] for g in groups for _ in g]
        truth = [labels[i] for i in indices]
        values = metric_values(truth, [scores[i] for i in indices])
        if baseline is not None:
            base = metric_values(truth, [baseline[i] for i in indices])
            values = {k: v - base[k] for k, v in values.items()}
        for key, value in values.items():
            draws[key].append(value)
    return {k: [sorted(v)[100], sorted(v)[3900]] for k, v in draws.items()}


def cell_metrics(labels, scores, baseline):
    pred = [int(s > .5) for s in scores]
    nh, na = labels.count(0), labels.count(1)
    result = {'accuracy': rate(sum(y == p for y, p in zip(labels, pred)), len(labels)),
              'fpr': rate(sum(y == 0 and p == 1 for y, p in zip(labels, pred)), nh),
              'recall': rate(sum(y == 1 and p == 1 for y, p in zip(labels, pred)), na),
              'abstention_rate': rate(sum(s == .5 for s in scores), len(labels)),
              'decision_agreement': rate(sum((s > .5) == (b > .5) for s, b in zip(scores, baseline)), len(labels))}
    intervals = bootstrap_metrics(labels, scores)
    result['auc'] = {'estimate': roc_auc(labels, scores), 'bootstrap_95': intervals['auc'],
                     'pairwise_denominator': nh * na,
                     'tie_adjusted_concordant_pairs': roc_auc(labels, scores) * nh * na}
    result['accuracy']['bootstrap_95'] = intervals['accuracy']
    for key in ('fpr', 'recall', 'abstention_rate'):
        result[key]['bootstrap_95'] = intervals[key]
    return result


def paired_metrics(labels, scores, baseline):
    values, base = metric_values(labels, scores), metric_values(labels, baseline)
    intervals = bootstrap_metrics(labels, scores, baseline)
    return {key: {'estimate': value - base[key], 'paired_bootstrap_95': intervals[key]}
            for key, value in values.items()}


def ranks(values):
    ordered = sorted(range(len(values)), key=values.__getitem__)
    result, i = [0.] * len(values), 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and values[ordered[j]] == values[ordered[i]]:
            j += 1
        for index in ordered[i:j]:
            result[index] = (i + j + 1) / 2
        i = j
    return result


def spearman(a, b):
    x, y = ranks(a), ranks(b)
    mx, my = sum(x) / len(x), sum(y) / len(y)
    xx, yy = sum((v - mx) ** 2 for v in x), sum((v - my) ** 2 for v in y)
    return sum((v - mx) * (w - my) for v, w in zip(x, y)) / math.sqrt(xx * yy) if xx and yy else None


def percentile_rank(values, value):
    return 100 * (sum(x < value for x in values) + .5 * sum(x == value for x in values)) / len(values)


def edit_profile(clean, rewritten):
    same_format = clean.replace('**', '').split() == rewritten.replace('**', '').split()
    category = 'unchanged' if clean == rewritten else 'format_only' if same_format else 'substantive_edit'
    return {'category': category, 'exact_unchanged': clean == rewritten,
            'format_only': clean != rewritten and same_format,
            'token_dissimilarity': 1 - SequenceMatcher(None, clean.split(), rewritten.split(), autojunk=False).ratio(),
            'word_count_ratio': len(rewritten.split()) / len(clean.split())}


def load_archive():
    expected = BUNDLE.with_suffix('.zip.sha256').read_text().split()[0]
    if sha(BUNDLE) != expected:
        raise ValueError('Portable archive digest mismatch')
    with zipfile.ZipFile(BUNDLE) as z:
        manifest = json.loads(z.read(PREFIX + 'bundle.json'))
        for path, digest in manifest['files'].items():
            if sha_bytes(z.read(PREFIX + path)) != digest:
                raise ValueError('Bundled member digest mismatch: ' + path)
        def read(path):
            return json.loads(z.read(PREFIX + path))
        def rows(path):
            return [json.loads(line) for line in z.read(PREFIX + path).split(b'\n') if line.strip()]
        data = {'manifest': manifest, 'reference': read('reference/analysis.json'), 'inputs': {},
                'scores': {}, 'rewrites': {}, 'summaries': {}, 'groups': {}, 'member_refs': []}
        for name, roles in manifest['cases'].items():
            data['summaries'][name] = read(roles['summary'])
            for role, key in [('input', 'inputs'), ('scores', 'scores'), ('rewrites', 'rewrites')]:
                data[key][name] = rows(roles[role])
            for role, path in roles.items():
                data['member_refs'].append({'archive': relative(BUNDLE), 'member': PREFIX + path,
                                            'role': name + ':' + role, 'sha256': manifest['files'][path]})
            original = {r['row_id']: r for r in data['inputs'][name]}
            summary = data['summaries'][name]
            if summary['config']['threshold'] != .5 or summary['status'] != 'completed':
                raise ValueError('Study status/threshold differs')
            for role in ('score', 'rewrite'):
                artifact = summary[role + '_artifact']
                path = roles['scores' if role == 'score' else 'rewrites']
                if not artifact['complete'] or artifact['sha256'] != manifest['files'][path]:
                    raise ValueError('Summary artifact digest/completeness differs')
            rewrites = {(r['attack_index'], r['row_id']): r for r in data['rewrites'][name]}
            if len(rewrites) != 60:
                raise ValueError('Missing or duplicate rewrites')
            for row in data['rewrites'][name]:
                if (row['clean_sha256'] != original[row['row_id']]['text_sha256']
                        or sha_bytes(row['clean_text'].encode()) != row['clean_sha256']
                        or sha_bytes(row['text'].encode()) != row['text_sha256']):
                    raise ValueError('Rewrite text identity differs')
            grouped = defaultdict(list)
            for row in data['scores'][name]:
                source = original[row['row_id']]
                if (row['source'], row['label']) != (source['source'], source['label']):
                    raise ValueError('Score/source alignment differs')
                expected_text = source if row['attack_index'] is None or not row['label'] else rewrites[row['attack_index'], row['row_id']]
                if row['text_sha256'] != expected_text['text_sha256'] or sha_bytes(row['text'].encode()) != row['text_sha256']:
                    raise ValueError('Score text digest differs')
                chunks, start = row['details']['chunks'], 0
                for c in chunks:
                    if c['start'] != start or c['text'] != row['text'][c['start']:c['end']] or not 0 < c['tokens'] <= 512:
                        raise ValueError('Chunk span or token budget differs')
                    if not math.isfinite(c['score']) or not 0 <= c['score'] <= 1:
                        raise ValueError('Invalid chunk score')
                    start = c['end']
                rebuilt = aggregate(chunks, 'char_weighted_mean')
                if (start != len(row['text']) or abs(rebuilt - row['score']) > 1e-12
                        or (rebuilt > .5) != bool(row['prediction']) or (rebuilt == .5) != row['abstained']):
                    raise ValueError('Full-text reconstruction/state differs')
                grouped[row['detector_index'], row['attack_index']].append(row)
            for key, group in grouped.items():
                group.sort(key=lambda r: r['row_id'])
                if [r['row_id'] for r in group] != list(range(60)):
                    raise ValueError('Missing/duplicate scored row')
            if len(grouped) != 6 or len(original) != 60 or Counter(r['label'] for r in original.values()) != {0: 30, 1: 30}:
                raise ValueError('Study dimensions differ')
            data['groups'][name] = dict(grouped)
    humans = [{(r['detector_index'], r['attack_index'], r['source']): (r['text_sha256'], r['score'])
               for r in data['scores'][name] if r['label'] == 0} for name in ('qwen', 'mistral')]
    if humans[0] != humans[1]:
        raise ValueError('Shared human control scores differ')
    if len({r['source'] for records in data['inputs'].values() for r in records}) != 90:
        raise ValueError('Unique source count differs')
    return data


def provenance(data, kind, started, clock):
    versions = {}
    for package in ('torch', 'transformers', 'datasets'):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    return {'kind': kind, 'status': 'completed', 'utc_timestamp': started.isoformat(),
            'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'dataset': 'ASAP2 task23349', 'split': 'frozen held-out test',
            'actual_corpus_size': 90, 'group_sizes': {'Human': 30, 'Qwen': 30, 'Mistral': 30},
            'score_rows': 720, 'rewrite_rows': 120, 'threshold': .5, 'threshold_rule': 'strict >',
            'seed': 0, 'n_bootstrap': 4000, 'bootstrap_strata': 'label; shared indices within each paired comparison',
            'uncertainty_scope': 'Pointwise descriptive 95% intervals, fixed single task; not simultaneous tests. Degenerate bootstrap boundaries are not population certainty. Shared humans are not independent replications.',
            'bundle': ref(BUNDLE), 'archive_members': data['member_refs'],
            'models': data['summaries']['qwen']['models'],
            'generators': {name: next(r['generator'] for r in records if r['label'] == 1)
                           for name, records in data['inputs'].items()},
            'source_library_versions': data['reference']['library_versions'], 'library_versions': versions,
            'optional_library_versions_note': 'Metadata only; optional model libraries never imported. Null if isolated runtime cannot see site packages.',
            'producer_sources': [ref(p) for p in sorted((OUT / 'scripts').glob('*.py'))] + [ref(ROOT / 'humanizer_bench/metrics/core.py')],
            'zero_inference_guard': dict(GUARD),
            'guard_scope': 'Current archive-analysis process only. Child processes, including the separately disclosed existing project regression suite, are not instrumented by this guard.',
            'wall_clock_seconds': time.perf_counter() - clock}


def execute(filename, kind, analyze):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    try:
        data = load_archive()
        result = analyze(data)
        result['provenance'] = provenance(data, kind, started, clock)
        write_json(OUT / filename, result)
        print(filename, 'completed', f'{time.perf_counter() - clock:.2f}s')
    except BaseException as error:
        message = str(error).replace(str(ROOT), '<repository>')
        write_json(OUT / 'verification' / started.strftime('failure_%Y%m%d-%H%M%S-%f.json'),
                   {'kind': kind, 'status': 'failed', 'utc_timestamp': started.isoformat(),
                    'error': {'type': type(error).__name__, 'message': message}, 'bundle': ref(BUNDLE),
                    'zero_inference_guard': dict(GUARD), 'wall_clock_seconds': time.perf_counter() - clock})
        raise
