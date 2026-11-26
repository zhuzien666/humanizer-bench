"""Package only new, scoped mining outputs, never historical path-bearing bundles."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import OUT, ROOT, ref, write_json
from check_public_sanitization import scan


def main():
    selected = sorted(set(list(OUT.glob('*.json')) + list(OUT.glob('*.md')) +
                          list((OUT / 'scripts').glob('*.py')) + list((OUT / 'figures').glob('*.png')) +
                          list((OUT / 'figures').glob('*.pdf')) + list((OUT / '.github/workflows').glob('*.yml')) +
                          [OUT / 'verification' / name for name in ('deliverable_checks.json', 'test_results.json',
                             'local_replay.json', 'visual_review.json', 'development_issues.json', 'sanitization.json')]))
    manifest_path = OUT / 'public_candidate_manifest.json'
    selected = [p for p in selected if p != manifest_path]
    # Fail before packaging. Scripts contain synthetic path-leak test fixtures,
    # so the declared JSON/MD release scan does not treat source patterns as leaks.
    report = scan([p for p in selected if p.suffix in ('.json', '.md')], ROOT)
    if report['warning_count']:
        write_json(OUT / 'verification/package_sanitization.json', report)
        raise ValueError('Candidate contains unredacted release evidence')
    write_json(manifest_path, {'kind': 'incremental_mining_candidate', 'utc_timestamp': datetime.now(timezone.utc).isoformat(),
        'files': [ref(p) for p in selected],
        'scope': 'New offline analysis increment only. Historical demo, source corpora, raw local logs and environment caches deliberately omitted. Requires the repository and referenced frozen demo for recomputation. No remote publication.',
        'ci_status': 'staged workflow only; local payload passed, remote matrix untested'})
    archive = OUT / 'v3_mining_review_candidate.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for path in selected + [manifest_path]:
            z.write(path, path.relative_to(ROOT).as_posix())
    package_report = scan([archive], ROOT)
    package_report['candidate'] = ref(archive)
    write_json(OUT / 'verification/package_sanitization.json', package_report)
    if package_report['warning_count']:
        raise ValueError('Packaged JSON/MD failed sanitization')
    print('Candidate packaged;', package_report['warning_count'], 'sanitization warnings')


if __name__ == '__main__':
    main()
