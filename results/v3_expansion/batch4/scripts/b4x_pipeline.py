"""Re-runnable coordinator: gate first, then one model process at a time."""
import os
import subprocess
import sys
from b4x_common import AREA, EXEC, ROOT, atomic_json, provenance, safe_error, verify_authorization


def main():
    verify_authorization()
    steps = [('b4x_scoring.py', 'gate', 'fast'), ('b4x_scoring.py', 'gate', 'hc3'),
             ('b4x_scoring.py', 'gate-finalize')]
    steps += [('b4x_scoring.py', 'full', key) for key in ('fast', 'hc3', 'radar', 'desklib')]
    steps += [('b4x_scoring.py', 'export'), ('b4x_analysis.py',), ('b4x_figures.py',), ('b4x_report.py',)]
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='4')
    try:
        for step in steps:
            # Analysis outputs are immutable. A completed stage may be skipped,
            # whereas a partial analysis needs review rather than overwriting.
            completed = {'b4x_analysis.py': AREA / 'batch4_full_matrix.csv',
                         'b4x_figures.py': AREA / 'figures/manifest.json',
                         'b4x_report.py': AREA / 'batch4_results_summary.json'}
            if step[0] in completed and completed[step[0]].exists():
                continue
            print('Stage:', ' '.join(step), flush=True)
            executable = '/usr/bin/python3' if step[0] == 'b4x_figures.py' else sys.executable
            subprocess.run([executable, '-B', str(AREA / 'scripts' / step[0]), *step[1:]],
                           cwd=ROOT, env=environment, check=True)
    except BaseException as error:
        path = EXEC / 'pipeline_stopped.json'
        if not path.exists():
            atomic_json(path, {**provenance('batch4_pipeline_stop'), 'status': 'stopped',
                        'step': list(step), 'error': safe_error(error),
                        'policy': 'Do not reset historical mismatch or failed successful-score evidence. Completed score checkpoints are reusable.'})
        raise
    print('4800 scores, offline analysis, figures and report complete. Final acceptance checks next.', flush=True)


if __name__ == '__main__':
    main()
