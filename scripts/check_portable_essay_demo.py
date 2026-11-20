"""Actually install and replay a built bundle outside the source tree, with guards."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]

GUARDED_REPLAY = r'''
import importlib.abc
import json
from pathlib import Path
import runpy
import sys

root, forbidden, report = map(Path, sys.argv[1:])
attempts = {"model_imports": [], "network": [], "original_repository_reads": []}
class NoModels(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in {"torch", "transformers", "datasets", "mlx", "mlx_lm", "numpy", "nltk"}:
            attempts["model_imports"].append(fullname)
            raise RuntimeError("Unexpected optional/model import: " + fullname)
sys.meta_path.insert(0, NoModels())
def audit(event, args):
    if event.startswith("socket."):
        attempts["network"].append(event)
        raise RuntimeError("Unexpected network operation: " + event)
    if event == "open" and isinstance(args[0], (str, bytes)):
        name = args[0].decode() if isinstance(args[0], bytes) else args[0]
        if Path(name).resolve().is_relative_to(forbidden):
            attempts["original_repository_reads"].append(name)
            raise RuntimeError("Unexpected original repository read")
sys.addaudithook(audit)
code = 0
try:
    runpy.run_path(str(root/"trial.py"), run_name="__main__")
except SystemExit as error:
    code = error.code or 0
finally:
    report.write_text(json.dumps({"exit_code": code, "attempts": attempts,
                                 "site_disabled": sys.flags.no_site,
                                 "isolated": sys.flags.isolated,
                                 "sys_path": sys.path}, indent=2)+"\n")
raise SystemExit(code)
'''


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check(archive):
    archive = Path(archive).resolve()
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    record = {"kind": "guarded_portable_essay_install_and_replay", "status": "running",
              "utc_timestamp": now.isoformat(), "checker_sha256": sha(__file__),
              "python": sys.version, "archive": {"path": str(archive), "sha256": sha(archive)},
              "scope": "Author-side macOS relocation/install check, not an independent human or another OS",
              "actual_corpus_size": 90, "seed": 0, "threshold": .5, "n_bootstrap": 4000}
    out = ROOT/now.strftime("results/software_portable-relocation_%Y%m%d-%H%M%S-%f.json")
    try:
        temporary = Path(tempfile.mkdtemp(prefix="humanizer-portable-trial-", dir="/private/tmp"))
        destination = temporary/"moved 档案 with spaces"
        destination.mkdir()
        with zipfile.ZipFile(archive) as stream:
            # This checker consumes only the locally generated zip. Still refuse traversal.
            for info in stream.infolist():
                if not (destination/info.filename).resolve().is_relative_to(destination.resolve()):
                    raise ValueError("Archive path escapes extraction root")
            stream.extractall(destination)
        bundle = destination/"humanizer-essay-demo"
        manifest = json.loads((bundle/"bundle.json").read_text(encoding="utf-8"))
        record["relocated_bundle"] = str(bundle)
        record["bundle_manifest_sha256"] = sha(bundle/"bundle.json")
        command = [sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", "--no-cache-dir",
                   "--disable-pip-version-check", "--target", str(bundle/"installed"), str(bundle/manifest["wheel"])]
        installed = subprocess.run(command, cwd=temporary, capture_output=True, text=True, check=False)
        record["installation"] = {"command": command, "exit_code": installed.returncode,
                                  "stdout": installed.stdout, "stderr": installed.stderr}
        if installed.returncode:
            raise ValueError("Offline wheel installation failed")
        # Read no source, editable hook, or third-party site package during the replay.
        env = {"PATH": os.environ.get("PATH", ""), "LANG": "en_US.UTF-8"}
        guarded_command = [sys.executable, "-I", "-S", "-B", "-c", GUARDED_REPLAY,
                           str(bundle), str(ROOT), str(temporary/"guards.json")]
        process = subprocess.run(guarded_command, cwd=temporary, env=env,
                                 capture_output=True, text=True, check=False)
        record["replay"] = {"command_interpreter": sys.executable, "flags": ["-I", "-S", "-B"],
                            "cwd": str(temporary), "exit_code": process.returncode,
                            "stdout": process.stdout, "stderr": process.stderr}
        record["guards"] = json.loads((temporary/"guards.json").read_text())
        if process.returncode or any(record["guards"]["attempts"].values()):
            raise ValueError("Guarded replay failed or attempted a forbidden operation")
        receipts = list((bundle/"outputs").glob("*/trial_receipt.json"))
        if len(receipts) != 1:
            raise ValueError("Expected exactly one replay receipt")
        receipt = json.loads(receipts[0].read_text(encoding="utf-8"))
        if receipt["status"] != "passed" or receipt["git_commit"] is not None:
            raise ValueError("Replay was unsuccessful or unexpectedly used Git provenance")
        replay_dir = out.with_suffix("")
        replay_dir.mkdir()
        for path in receipts[0].parent.iterdir():
            if path.is_file():
                import shutil
                shutil.copyfile(path, replay_dir/path.name)
        record["receipt"] = receipt
        record["retained_output_directory"] = str(replay_dir.relative_to(ROOT))
        # Deliberately corrupt one byte in the copied evidence, then require rejection.
        victim = bundle/manifest["cases"]["qwen"]["input"]
        original = victim.read_bytes()
        victim.write_bytes(original+b"\n")
        tampered = subprocess.run(guarded_command, cwd=temporary, env=env,
                                  capture_output=True, text=True, check=False)
        victim.write_bytes(original)
        failed_paths = [p for p in (bundle/"outputs").glob("*/trial_receipt.json") if p != receipts[0]]
        rejected = json.loads(failed_paths[0].read_text(encoding="utf-8")) if len(failed_paths) == 1 else {}
        (replay_dir/"intentional-tamper-rejection.json").write_text(json.dumps(rejected, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        record["intentional_tamper"] = {"exit_code": tampered.returncode, "receipt": rejected,
                                         "guards": json.loads((temporary/"guards.json").read_text())}
        if (tampered.returncode != 1 or rejected.get("status") != "failed"
                or "hash differs" not in rejected.get("error", {}).get("message", "")
                or any(record["intentional_tamper"]["guards"]["attempts"].values())):
            raise ValueError("Tampered evidence was not cleanly rejected")
        record.update(status="passed", fresh_install=True, unrelated_working_directory=True,
                      unicode_and_spaces_path=True, git_checkout_required=False,
                      independent_human_trial_completed=False)
    except Exception as error:
        record.update(status="failed", error={"type": type(error).__name__, "message": str(error),
                                               "traceback": traceback.format_exc()})
    record["wall_clock_seconds"] = time.perf_counter()-clock
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(out)
    if record["status"] != "passed":
        raise RuntimeError(record["error"]["message"])
    return out


if __name__ == "__main__":
    check(sys.argv[1])
