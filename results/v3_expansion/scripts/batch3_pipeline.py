"""Local sequential coordinator; every stage replays immutable checkpoints."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import OUT, provenance, ref
from batch3_runtime import ADDENDUM, BATCH, atomic_json, status, verify_authorization


def main():
    verify_authorization()
    BATCH.mkdir(exist_ok=True)
    with (BATCH / 'runner.lock').open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        stages = [('batch3_text.py', 'smoke'), ('batch3_text.py', 'generate', 'qwen'),
                  ('batch3_text.py', 'generate', 'mistral'), ('batch3_text.py', 'generate', 'gemma'),
                  ('batch3_text.py', 'freeze'), ('batch3_text.py', 'merge'),
                  ('batch3_text.py', 'rewrite'), ('batch3_quality.py',), ('batch3_finish.py',)]
        started = time.perf_counter()
        run_id = str(time.time_ns())
        report = {**provenance('authorized_local_batch3_execution'), 'status': 'running',
                  'registration': ref(ADDENDUM), 'run_id': run_id, 'detectors': [],
                  'attacks': ['sentence_merge', 'instruct_paraphrase_v2b'],
                  'power_management': 'Launched under caffeinate -dims when available; no permanent power settings changed.',
                  'stages_completed': []}
        target = BATCH / 'runs' / (run_id + '.json')
        atomic_json(target, report)
        try:
            for stage in stages:
                report['active_stage'] = list(stage)
                atomic_json(target, report, exclusive=False)
                command = [sys.executable, '-B', str(Path(__file__).parent / stage[0]), *stage[1:]]
                environment = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1',
                               'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1'}
                subprocess.run(command, check=True, cwd=OUT.parents[1], env=environment)
                report['stages_completed'].append(list(stage))
                atomic_json(target, report, exclusive=False)
            report['status'] = 'completed_pending_maintainer_review'
            status('batch3_completed', 1, 1, batch4_started=False)
        except BaseException as error:
            report.update(status='interrupted_or_failed', error_type=type(error).__name__)
            raise
        finally:
            report['wall_clock_seconds'] = time.perf_counter() - started
            atomic_json(target, report, exclusive=False)


if __name__ == '__main__':
    main()
