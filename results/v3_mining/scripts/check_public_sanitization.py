"""WP1.5: fail closed on local paths/host identifiers in candidate JSON/MD."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import socket
import sys
import zipfile

PATTERNS = {
    'unix_local_absolute_path': r'/(?:Users|home|private|tmp|var|opt|Volumes|Applications|Library|mnt|root|usr|System|etc|dev|srv|run|media)/[^\s"<>]*',
    'windows_local_absolute_path': r'(?<![A-Za-z0-9_])[A-Za-z]:[\\/][^\s"<>]+',
    'file_uri': r'file://[^\s"<>]+',
    'local_host_name': r'\b[\w.-]+\.local\b',
    'user_host_pair': r'\b[\w.-]+@[\w.-]+\.(?:local|lan|internal)\b',
    'private_network_address': r'\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01])|127\.\d{1,3})\.\d{1,3}\.\d{1,3}\b',
    'host_identity_field': r'["\'](?:hostname|host_name|computer_name|nodename|machine_name)["\']\s*:\s*["\'](?!redacted|unknown|<)[^"\']+["\']',
    'unc_network_path': r'\\\\[A-Za-z0-9_-]+\\[A-Za-z0-9_$-]+',
}


def find_issues(content):
    # JSON serializes backslashes twice. Check the decoded text as well.
    texts = [content]
    try:
        def strings(value):
            if isinstance(value, dict):
                return [s for k, v in value.items() for s in [str(k), *strings(v)]]
            if isinstance(value, list):
                return [s for v in value for s in strings(v)]
            return [value] if isinstance(value, str) else []
        texts += strings(json.loads(content))
    except (ValueError, TypeError):
        pass
    found = {name for name, pattern in PATTERNS.items() if any(re.search(pattern, t, re.I) for t in texts)}
    hostname = socket.gethostname()
    if len(hostname) >= 4 and any(hostname in t for t in texts):
        found.add('current_host_identity')
    return sorted(found)


def scan(paths, root):
    scanned, issues = [], []
    for path in paths:
        path = path.resolve()
        if path.suffix.lower() == '.zip':
            with zipfile.ZipFile(path) as archive:
                contents = [(path.relative_to(root).as_posix() + '!' + name, archive.read(name))
                            for name in sorted(archive.namelist()) if Path(name).suffix.lower() in ('.json', '.jsonl', '.md')]
        else:
            contents = [(path.relative_to(root).as_posix(), path.read_bytes())]
        for name, content in contents:
            digest = hashlib.sha256(content).hexdigest()
            warnings = find_issues(content.decode('utf-8'))
            scanned.append({'path': name, 'sha256': digest})
            if warnings:
                issues.append({'path': name, 'rules': warnings})  # Never echo the leaked value.
    return {'status': 'passed' if not issues else 'failed', 'warning_count': len(issues),
            'scanned_file_count': len(scanned), 'files': scanned, 'issues': issues,
            'scope': 'Candidate JSON, JSONL and Markdown only; paths and host identifiers, not a general privacy/license/PII certification.',
            'utc_timestamp': datetime.now(timezone.utc).isoformat()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('paths', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    selected = set()
    for path in args.paths:
        if path.is_dir():
            selected.update(p for p in path.rglob('*') if p.is_file() and p.suffix.lower() in ('.json', '.jsonl', '.md'))
        else:
            selected.add(path)
    selected = {p.resolve() for p in selected}
    selected.discard(args.output.resolve())
    report = scan(sorted(selected), root)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'], report['scanned_file_count'], 'files;', report['warning_count'], 'warnings')
    return 0 if not report['issues'] else 1


if __name__ == '__main__':
    sys.exit(main())
