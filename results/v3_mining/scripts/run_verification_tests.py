"""Record actual regression exits/counts and validate the staged CI configuration."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import ROOT, OUT, load_archive, provenance, ref, write_json


def main():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    data = load_archive()
    report = {'status': 'running', 'regression_scope': 'Existing project tests include real model technical fixtures, not study-text inference. Archive-analysis guards do not cover child test processes.'}
    environment = dict(os.environ)
    flags = ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'DISABLE_SAFETENSORS_CONVERSION', 'HF_HUB_DISABLE_TELEMETRY')
    environment.update({name: '1' for name in flags})
    try:
        for name, command in [('mining_tests', [sys.executable, '-I', '-S', '-m', 'unittest', 'discover', '-s', 'results/v3_mining/scripts', '-p', 'test_mining.py']),
                              ('project_suite', [sys.executable, '-m', 'pytest', '-q'])]:
            step_clock = time.perf_counter()
            result = subprocess.run(command, cwd=ROOT, env=environment, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            log = OUT / 'verification' / (name + '_final.log')
            log.write_text(result.stdout, encoding='utf-8')
            match = re.search(r'(\d+) passed', result.stdout) if name == 'project_suite' else re.search(r'Ran (\d+) tests', result.stdout)
            report[name] = {'exit_code': result.returncode, 'passed': int(match[1]) if match and result.returncode == 0 else None,
                            'wall_clock_seconds': time.perf_counter() - step_clock, 'log': ref(log)}
            if result.returncode:
                raise RuntimeError('Regression step failed: ' + name)
        import yaml
        path = OUT / '.github/workflows/replay-ci.yml'
        workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        matrix = workflow['jobs']['replay']['strategy']['matrix']
        assert matrix['os'] == ['ubuntu-latest', 'macos-latest']
        assert matrix['python-version'] == ['3.10', '3.12']
        assert 'workflow_dispatch' in workflow['on']
        assert any('python3 -I -S trial.py' in s.get('run', '') for s in workflow['jobs']['replay']['steps'])
        report['workflow_validation'] = {'status': 'passed_static_yaml_and_matrix_check', 'matrix_combinations': 4,
                                         'workflow': ref(path), 'yaml_version': yaml.__version__,
                                         'limitation': 'Not an actionlint or remote execution result. Local payload execution is recorded separately.'}
        report['status'] = 'passed'
    except Exception as error:
        report['status'] = 'failed'
        report['error'] = {'type': type(error).__name__, 'message': str(error).replace(str(ROOT), '<repository>')}
        raise
    finally:
        report['offline_environment'] = {name: environment[name] for name in flags}
        report['provenance'] = provenance(data, 'local_regression_and_workflow_checks', started, clock)
        write_json(OUT / 'verification/test_results.json', report)
    print('Regression and staged workflow checks passed')


if __name__ == '__main__':
    main()
