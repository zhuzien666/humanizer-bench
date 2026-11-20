"""The real-study entry point must enforce local inference before model imports."""

import json
from pathlib import Path
import subprocess
import sys


def test_study_entrypoint_disables_hub_and_conversion_before_inference():
    names = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "DISABLE_SAFETENSORS_CONVERSION", "HF_HUB_DISABLE_TELEMETRY")
    env = {name: "0" for name in names}
    program = "import scripts.run_essay_matrix as study; study.assert_offline_policy(); import os,json; print(json.dumps({n:os.environ.get(n) for n in " + repr(names) + "}))"
    result = subprocess.run([sys.executable, "-c", program], cwd=Path(__file__).resolve().parents[1],
                            env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert set(json.loads(result.stdout).values()) == {"1"}


def test_study_rejects_an_already_imported_online_hub():
    env = {"HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "0"}
    program = """from huggingface_hub import constants
assert not constants.HF_HUB_OFFLINE
import scripts.run_essay_matrix as study
try:
    study.assert_offline_policy()
except RuntimeError:
    print('rejected stale online import')
else:
    raise AssertionError('must reject the already initialized online library')
"""
    result = subprocess.run([sys.executable, "-c", program], cwd=Path(__file__).resolve().parents[1],
                            env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "rejected stale online import"
