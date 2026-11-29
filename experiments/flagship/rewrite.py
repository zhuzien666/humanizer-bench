"""Final shared sentence-merge and paragraph-level v2b transformations."""
import argparse
import hashlib
from pathlib import Path
import re
from humanizer_bench.attacks.sentence_merge import SentenceMergeAttack
from .generate import BatchGenerator
from .io import CONFIG, checkpoint, jsonl, output_directory, read_json, sha_bytes, write_jsonl


def paragraph_parts(text):
    """Blank-line paragraphs; retain delimiters and letter scaffolding verbatim."""
    parts = []
    # Capturing blank lines preserves every original character, including CRLF.
    for span in re.split(r'((?:\r?\n[ \t]*){2,})', text):
        if not span:
            continue
        stripped = span.strip()
        lines = [line.strip() for line in stripped.splitlines() if line.strip()]
        structural = bool(lines) and all(
            re.fullmatch(r'\[.*\]', line)
            or re.fullmatch(r'Dear .+,', line)
            or line in ('Sincerely,', 'Yours sincerely,', 'Respectfully,')
            or (line.startswith('**') and line.endswith('**'))
            or line.startswith('# ')
            for line in lines)
        action = 'preserve' if not stripped or structural else 'rewrite'
        reason = 'blank_delimiter' if not stripped else 'letter_scaffolding_or_heading' if structural else 'prose_paragraph'
        parts.append({'part_index': len(parts), 'action': action, 'reason': reason, 'text': span})
    return parts


def paragraph_seed(source_request_id, part_index):
    material = f'v2b\0{source_request_id}\0{part_index}'.encode()
    return int.from_bytes(hashlib.sha256(material).digest()[:4], 'big')


def rewrite_one(source, condition, out, generator=None):
    source_id = source['source_id']
    text = source['text']
    if sha_bytes(text.encode()) != source['text_sha256']:
        raise ValueError('Input text hash differs')
    protocol = read_json(CONFIG / 'protocol.json')
    settings = protocol['rewrite']
    identity = {'source_id': source_id, 'input_text_sha256': source['text_sha256'],
                'condition': condition, 'settings': settings if condition == 'instruct_paraphrase_v2b' else protocol['sentence_merge']}

    def transform():
        if condition == 'sentence_merge':
            return SentenceMergeAttack(**protocol['sentence_merge']).transform(text)
        pieces = []
        for part in paragraph_parts(text):
            if part['action'] == 'preserve':
                pieces.append(part['text'])
                continue
            request = {'paragraph': part['text'], 'model': settings['model'],
                       'seed': paragraph_seed(source_id, part['part_index']), 'rewrite_protocol': settings['protocol']}
            part_identity = {**identity, 'part_index': part['part_index'], 'request': request}
            payload = checkpoint(out / 'paragraphs' / source_id / (str(part['part_index']) + '.json'),
                                 part_identity, lambda request=request: generator(request))
            pieces.append(payload['text'])
        return ''.join(pieces)

    result = checkpoint(out / 'checkpoints' / condition / (source_id + '.json'), identity, transform)
    return {**source, 'sample_id': 'ai:' + source_id + ':' + condition, 'condition': condition,
            'input_text_sha256': source['text_sha256'], 'text': result, 'text_sha256': sha_bytes(result.encode())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True, help='locally generated clean AI JSONL')
    parser.add_argument('--condition', choices=('sentence_merge', 'instruct_paraphrase_v2b'), required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    sources = jsonl(args.input)
    if not sources or any(row['condition'] != 'clean' for row in sources):
        raise ValueError('Expected clean source inputs, never a second rewrite of rewritten text')
    if len({row['source_id'] for row in sources}) != len(sources):
        raise ValueError('Duplicate source identities')
    out = output_directory(args.out)
    settings = read_json(CONFIG / 'protocol.json')['rewrite']['model']
    generator = BatchGenerator(settings, 'rewriter') if args.condition == 'instruct_paraphrase_v2b' else None
    rows = [rewrite_one(source, args.condition, out, generator) for source in sources]
    write_jsonl(out / (args.condition + '.jsonl'), rows)
    print('Rewrote', len(rows), 'texts; the same saved outputs can be shared by every detector')


if __name__ == '__main__':
    main()
