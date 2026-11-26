# Authorized Batch3 resume

From the repository root, run the same command. Completed records are verified and reused. Never remove checkpoints or alter old registrations.

```sh
caffeinate -dims .venv/bin/python -B results/v3_expansion/scripts/batch3_pipeline.py >> results/v3_expansion/batch3/run.log 2>&1
```

Status is `batch3/status.json`. A retained non-interruption failure requires a separately frozen amendment, not deletion or silent rerun. Only Batch3 is authorized.

## After the coordinator has exited successfully

Run the following local checks before handing back. Do not run concurrently with GPU generation.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS="-p no:cacheprovider" .venv/bin/python -m pytest -q > results/v3_expansion/verification/batch3_project_tests_after.log 2>&1
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m unittest discover -s results/v3_expansion/scripts -p "test_*.py" > results/v3_expansion/verification/batch3_all_contracts_after.log 2>&1
.venv/bin/python -B results/v3_expansion/scripts/batch3_handoff.py
```

The handoff performs post-test preservation/model hashes, anonymous-package checks, final new-artifact hashes and public-evidence sanitization. It writes batch3_completion_summary.json and batch3_completion_summary.md. Then stop for review.
