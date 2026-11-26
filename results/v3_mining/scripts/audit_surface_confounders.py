"""WP1.2: exact, deliberately simple surface features. No fitted classifier."""
from collections import Counter
from datetime import datetime, timezone
import math
from pathlib import Path
import re
from statistics import mean, pstdev
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import (OUT, distribution, execute, percentile_rank, provenance,
                           rate, spearman, write_json)

DEFINITIONS = {
    'word_count': 'len(text.split()), whitespace tokens, including punctuation-only tokens.',
    'character_count': 'len(text), Unicode code points including whitespace.',
    'paragraph_count': 'Nonempty spans separated by blank lines (newline, optional horizontal whitespace, newline).',
    'chunk_count_fast': 'len(saved clean Fast chunks), tokenizer-specific, no retokenization.',
    'chunk_count_hc3': 'len(saved clean HC3 chunks), tokenizer-specific, no retokenization.',
    'mean_sentence_words': 'Mean whitespace-word count over nonempty re.split(r"[.!?]+(?:\\s+|$)", text.strip()); heuristic, abbreviations/decimals may be missegmented.',
    'sentence_words_std': 'Population standard deviation of the same sentence word counts;0 if fewer than2.',
    'sentence_words_cv': 'Population standard deviation / mean sentence words;0 if no words.',
    'markdown_emphasis_count': 'Count nonoverlapping literal ** occurrences.',
    'heading_list_marker_count': 'Number of lines matching optional whitespace then #{1,6}+space, [-*+]+space, or digits+[.)]+space.',
    'quote_frequency_per_1000_chars': '1000 * count ASCII double quotes and curly single/double quotation marks / Unicode characters. Curly apostrophes are included; ASCII apostrophes excluded.',
    'dash_frequency_per_1000_chars': '1000 * count en/em dashes / Unicode characters; ordinary hyphens excluded.',
    'type_token_ratio': 'Distinct lowercased lexical tokens / lexical tokens, token regex [A-Za-z]+(?:[apostrophe][A-Za-z]+)*, straight/curly apostrophes. Length-sensitive.',
    'orthographic_anomaly_proxy_rate': 'Fraction of lowercase lexical tokens containing a letter repeated>=3 consecutively OR >=5 consecutive consonants [b-df-hj-np-tv-z]. A coarse character proxy, NOT a dictionary spelling error rate; may flag names and miss ordinary misspellings.',
    'all_caps_token_rate': 'Fraction of lexical tokens length>=2 with all letters uppercase; denominator all lexical tokens.',
    'punctuation_anomaly_rate': 'Fraction of whitespace tokens containing repeated [!?.,;:] of length>=2; ellipses count, not a grammar measure.',
}


def features(text, chunk_counts):
    words = text.split()
    lexical = re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)*", text)
    lower = [w.lower() for w in lexical]
    sentences = [len(s.split()) for s in re.split(r'[.!?]+(?:\s+|$)', text.strip()) if s.strip()]
    avg = mean(sentences) if sentences else 0
    std = pstdev(sentences) if len(sentences) > 1 else 0
    return {'word_count': len(words), 'character_count': len(text),
            'paragraph_count': sum(bool(s.strip()) for s in re.split(r'\n[ \t]*\n+', text)),
            'chunk_count_fast': chunk_counts[0], 'chunk_count_hc3': chunk_counts[1],
            'mean_sentence_words': avg, 'sentence_words_std': std, 'sentence_words_cv': std / avg if avg else 0,
            'markdown_emphasis_count': text.count('**'),
            'heading_list_marker_count': len(re.findall(r'^\s*(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+)', text, re.M)),
            'quote_frequency_per_1000_chars': 1000 * sum(text.count(c) for c in '"“”‘’') / max(1, len(text)),
            'dash_frequency_per_1000_chars': 1000 * sum(text.count(c) for c in '–—') / max(1, len(text)),
            'type_token_ratio': len(set(lower)) / max(1, len(lower)),
            'orthographic_anomaly_proxy_rate': sum(bool(re.search(r'([a-z])\1{2,}|[b-df-hj-np-tv-z]{5,}', w)) for w in lower) / max(1, len(lower)),
            'all_caps_token_rate': sum(len(w) >= 2 and w.isupper() for w in lexical) / max(1, len(lexical)),
            'punctuation_anomaly_rate': sum(bool(re.search(r'[!?.,;:]{2,}', w)) for w in words) / max(1, len(words))}


def overlap(a, b):
    """Fixed10 pooled equal-width bins. Descriptive, bin-sensitive overlap."""
    lo, hi = min(a + b), max(a + b)
    if lo == hi:
        return {'estimate': 1., 'n_a': len(a), 'n_b': len(b), 'bin_edges': [lo, hi]}
    width = (hi - lo) / 10
    def hist(v):
        return Counter(min(9, int((x - lo) / width)) for x in v)
    ha, hb = hist(a), hist(b)
    return {'estimate': sum(min(ha[i] / len(a), hb[i] / len(b)) for i in range(10)),
            'n_a': len(a), 'n_b': len(b), 'bin_edges': [lo + i * width for i in range(11)]}


def analyze(data):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    records = []
    for name, originals in data['inputs'].items():
        clean = {d: {r['row_id']: r for r in data['groups'][name][d, None]} for d in (0, 1)}
        for r in originals:
            if not r['label'] and name != 'qwen':
                continue
            counts = {d: len(clean[d][r['row_id']]['details']['chunks']) for d in (0, 1)}
            records.append({'group': name.title() if r['label'] else 'Human', 'row_id': r['row_id'],
                            'source': r['source'], 'text_sha256': r['text_sha256'],
                            'features': features(r['text'], counts),
                            'scores': {clean[d][r['row_id']]['detector']: clean[d][r['row_id']]['score'] for d in (0, 1)}})
    group_names = ('Human', 'Qwen', 'Mistral')
    groups = {name: [r for r in records if r['group'] == name] for name in group_names}
    if any(len(rows) != 30 for rows in groups.values()):
        raise ValueError('Deduplicated group size differs')
    distributions, correlations = {}, []
    for feature in DEFINITIONS:
        distributions[feature] = {'groups': {name: distribution([r['features'][feature] for r in rows]) for name, rows in groups.items()},
            'pairwise_histogram_overlap': {a + '_vs_' + b: overlap([r['features'][feature] for r in groups[a]], [r['features'][feature] for r in groups[b]])
                                          for a, b in [('Human', 'Qwen'), ('Human', 'Mistral'), ('Qwen', 'Mistral')]}}
    scopes = {**groups, 'AI_pooled': groups['Qwen'] + groups['Mistral']}
    for group, rows in scopes.items():
        for detector in records[0]['scores']:
            for feature in DEFINITIONS:
                rho = spearman([r['features'][feature] for r in rows], [r['scores'][detector] for r in rows])
                correlations.append({'group': group, 'n': len(rows), 'detector': detector, 'feature': feature,
                                     'spearman_rho': rho, 'undefined_reason': 'constant feature or score' if rho is None else None})
    fast = next(d for d in records[0]['scores'] if d.startswith('fast_'))
    flagged = [r for r in groups['Human'] if r['scores'][fast] > .5]
    profiles = []
    for r in flagged:
        profiles.append({**r, 'empirical_percentiles': {feature: {name: percentile_rank([x['features'][feature] for x in rows], r['features'][feature])
                                                             for name, rows in groups.items()} for feature in DEFINITIONS},
                         'percentile_definition': '100*(count(group value<x)+0.5*count(group value=x))/n, midrank empirical CDF'})
    profile = {'profiles': profiles, 'fast_human_fpr': rate(len(flagged), 30),
               'abstention_rate': rate(sum(r['scores'][fast] == .5 for r in groups['Human']), 30),
               'scope': 'Posthoc descriptive4-of30 case profiles, not causal or a powered significance test. Character anomaly proxy is not a spelling assessment.',
               'feature_definitions': DEFINITIONS, 'provenance': provenance(data, 'false_positive_human_surface_profiles', started, clock)}
    write_json(OUT / 'false_positive_humans_profile.json', profile)
    return {'feature_definitions': DEFINITIONS, 'records': records, 'distributions': distributions,
            'correlations': correlations, 'group_sizes': {n: len(r) for n, r in groups.items()},
            'overlap_definition': 'Sum of min bin proportions in10 equal-width bins spanning each pair pooled min/max. Constant pooled feature gives overlap1. Bin-dependent descriptive coefficient, not evidence of equivalence; no CI claimed for a histogram coefficient.',
            'scope': 'Posthoc observational surface audit only. No causal claims, hypothesis selection, label changes, sample filtering, threshold calibration or inference. AI_pooled correlation can reflect generator differences. All correlations exploratory, no significance tests. Character proxy cannot establish spelling accuracy.'}


if __name__ == '__main__':
    execute('confounder_audit.json', 'offline_surface_confounder_audit', analyze)
