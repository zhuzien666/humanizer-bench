"""Execute the workflow's offline payload locally, retaining only safe summaries."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import BUNDLE, OUT, PREFIX, load_archive, provenance, ref, write_json


def main():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    data = load_archive()
    report = {'status': 'running', 'workflow': ref(OUT / '.github/workflows/replay-ci.yml'),
              'local_runtime': {'os': platform.system(), 'python': platform.python_version()},
              'remote_status': 'not run; workflow staged only; no network publication authorized',
              'matrix': {'os': ['ubuntu-latest', 'macos-latest'], 'python': ['3.10', '3.12']},
              'matrix_validation': 'Configuration inspected; local execution does not certify other OS/Python combinations.',
              'steps': []}
    try:
        with tempfile.TemporaryDirectory(prefix='replay-', dir=OUT / 'verification') as temporary:
            with zipfile.ZipFile(BUNDLE) as bundle:
                bundle.extractall(temporary)
            root = Path(temporary) / PREFIX.rstrip('/')
            wheel = next((root / 'wheels').glob('*.whl'))
            for name, command in [('install_bundled_wheel', [sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-index', '--no-deps', '--no-compile', '--target', 'installed', str(wheel)]),
                                  ('isolated_archive_replay', [sys.executable, '-I', '-S', 'trial.py'])]:
                result = subprocess.run(command, cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                # Keep execution output, but redact ephemeral author/runtime paths.
                output = result.stdout.replace(str(root), '<temporary-demo>').replace(str(Path(sys.executable).parent), '<python-runtime>')
                (OUT / 'verification' / (name + '.log')).write_text(output, encoding='utf-8')
                report['steps'].append({'name': name, 'exit_code': result.returncode,
                                        'log': ref(OUT / 'verification' / (name + '.log'))})
                if result.returncode:
                    raise RuntimeError('Replay step failed: ' + name)
            receipt_path = next((root / 'outputs').glob('*/trial_receipt.json'))
            receipt = json.loads(receipt_path.read_text())
            report['receipt_fields'] = {key: receipt[key] for key in (
                'status', 'actual_corpus_size', 'score_rows', 'rewrite_rows', 'cells', 'paired_differences',
                'generator_contrasts', 'comparison', 'seed', 'threshold', 'n_bootstrap',
                'manifest_sha256', 'reference_analysis_sha256', 'analysis_source_sha256')}
            report['raw_receipt_sha256'] = __import__('hashlib').sha256(receipt_path.read_bytes()).hexdigest()
            report['raw_receipt_policy'] = 'Temporary raw receipt omitted after extracting the listed fields. Its runtime paths are not copied into public evidence; digest preserves byte identity only, not availability.'
            report['status'] = 'passed'
    except Exception as error:
        report['status'] = 'failed'
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        report['provenance'] = provenance(data, 'local_offline_ci_payload_replay', started, clock)
        write_json(OUT / 'verification/local_replay.json', report)
    print('Offline local replay passed')


if __name__ == '__main__':
    main()
