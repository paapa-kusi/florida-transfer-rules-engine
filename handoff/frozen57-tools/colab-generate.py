from pathlib import Path
import json
import os
import signal
import subprocess
import sys
import tarfile
import time

root = Path("/content/transfer-frozen-runtime")
checkout = root / "checkout"
run_relative = Path("build/fresh-policy-eval/runs/approved-2026-12-11")
run_dir = checkout / run_relative
runner = checkout / "research/fresh_policy_eval/runner/fresh_runner.py"
archive = Path("/content/transfer-frozen-results.tar.gz")
status = Path("/content/transfer-frozen-status.json")

def main():
    (root / "started").touch(exist_ok=False)
    receipts = {}
    started = time.monotonic()
    try:
        for model in ("qwen", "llama"):
            print("Running frozen generation for " + model, flush=True)
            cmd = [sys.executable, "-I", "-B", str(runner), "generate", "--dataset", "fresh",
                   "--run-dir", str(run_relative), "--approval", str(root / "approval.json"),
                   "--model", model, "--endpoint", "http://127.0.0.1:11434"]
            with (root / f"{model}.log").open("w") as log:
                task = subprocess.Popen(cmd, cwd=checkout, stdout=log, stderr=log, start_new_session=True)
                while task.poll() is None and time.monotonic() - started < 5700:
                    time.sleep(20)
                    print("Frozen run active; elapsed seconds " + str(round(time.monotonic() - started)), flush=True)
                if task.poll() is None:
                    os.killpg(task.pid, signal.SIGTERM)
                    task.wait(timeout=15)
            receipts[model] = task.returncode
            if task.returncode:
                break
    finally:
        with tarfile.open(archive, "w:gz") as tar:
            for file in sorted((run_dir / "drafts").glob("*/*")):
                tar.add(file, arcname=str(file.relative_to(run_dir)), recursive=False)
            for path in sorted(root.glob("*.log")):
                if path.name != "ollama.log":
                    tar.add(path, arcname=path.name, recursive=False)
            tar.add("/content/transfer-runtime-setup.json", arcname="runtime-receipt.json")
        status.write_text(json.dumps({"return_codes": receipts, "elapsed_seconds": time.monotonic() - started}) + "\n")
    print("Generation receipt ready", flush=True)

main()
