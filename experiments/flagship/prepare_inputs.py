"""Recover selected human inputs and validate separately obtained task materials."""
import argparse
import csv
from pathlib import Path
import zipfile
import io

from .io import CONFIG, DATA, jsonl, read_json, sha_bytes, write_jsonl, output_directory


def recover_humans(csv_path, selection_path=DATA / 'human_selection.csv'):
    csv_path = Path(csv_path)
    if csv_path.suffix == '.zip':
        if sha_bytes(csv_path.read_bytes()) != read_json(CONFIG / 'protocol.json')['dataset']['archive_sha256']:
            raise ValueError('Publisher archive hash differs from the pinned version')
        with zipfile.ZipFile(csv_path) as archive:
            raw = archive.read(read_json(CONFIG / 'protocol.json')['dataset']['csv_member'])
    else:
        raw = csv_path.read_bytes()
    originals = {row['essay_id']: row for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))}
    with Path(selection_path).open(newline='') as stream:
        selected = list(csv.DictReader(stream))
    result = []
    for selection in selected:
        source = originals[selection['source_id'].removeprefix('ASAP2:')]
        text = source['full_text']
        if sha_bytes(text.encode()) != selection['text_sha256']:
            raise ValueError('Publisher essay differs from frozen selection: ' + selection['source_id'])
        result.append({**selection, 'row_id': int(selection['row_id']), 'label': 0,
                       'source': selection['source_id'], 'sample_id': 'human:' + selection['task_id'] + ':' + selection['source_id'],
                       'condition': 'human', 'generator_key': None, 'text': text})
    if len(result) != 180:
        raise ValueError('Expected 60 development and 120 held-out humans')
    return result


def checked_tasks(path):
    tasks = {row['task_id']: row for row in jsonl(path)}
    for spec in read_json(CONFIG / 'protocol.json')['tasks']:
        task = tasks[spec['task_id']]
        for field in ('instruction', 'source_text'):
            if sha_bytes(task[field].encode()) != spec[field + '_sha256']:
                raise ValueError('Task material hash differs: ' + spec['task_id'] + '/' + field)
    return tasks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', required=True, type=Path, help='publisher CSV or its original ZIP')
    parser.add_argument('--tasks', type=Path, help='separately obtained task JSONL, checked against the frozen hashes')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    rows = recover_humans(args.csv)
    if args.tasks:
        checked_tasks(args.tasks)
    out = output_directory(args.out)
    for split, filename in [('development', 'development_humans.jsonl'), ('test', 'test_humans.jsonl')]:
        selected = [r for r in rows if r['split'] == split]
        write_jsonl(out / filename, [{**r, 'row_id': i} for i, r in enumerate(selected)])
    print('Recovered and hash-checked', len(rows), 'human inputs; no inference performed')


if __name__ == '__main__':
    main()
