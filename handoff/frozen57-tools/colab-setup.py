from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import time
import urllib.request

ROOT = Path("/content/transfer-frozen-runtime")
CAPSULE = Path("/content/transfer-inference.tar.gz")
SETUP = ROOT.parent / "transfer-runtime-setup.json"
BASE = "http://127.0.0.1:11434"
BIN = ROOT / "ollama/bin/ollama"
RUN = ROOT / "checkout" / "build/fresh-policy-eval/runs/approved-2026-12-11"
OLLAMA = "https://github.com/ollama/ollama/releases/download/v0.40.21/ollama-linux-amd64.tar.zst"
OLLAMA_SHA = "cd138f8e33433ad7d5c227859e7dc04f6333e69fb1ad1729da5d972602064d7b"
ENV = {**os.environ, "OLLAMA_HOST": "127.0.0.1:11434", "OLLAMA_MODELS": str(ROOT / "models"),
       "OLLAMA_NO_CLOUD": "1", "OLLAMA_MAX_LOADED_MODELS": "1"}
URL = ROOT / "checkout" / "research/fresh_policy_eval/runner/fresh_runner.py"

def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def model_inventory():
    with urllib.request.urlopen(BASE + "/api/tags", timeout=3) as response:
        return {item["name"]: item["digest"] for item in json.load(response)["models"]}

def gpu_smoke(model):
    payload = json.dumps({"model": model, "prompt": "What is Florida's capital city?",
                          "stream": False, "keep_alive": "2m",
                          "options": {"temperature": 0, "seed": 0, "num_predict": 16}}).encode()
    request = urllib.request.Request(BASE + "/api/generate", data=payload,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.load(response)
    with urllib.request.urlopen(BASE + "/api/ps", timeout=10) as response:
        state = json.load(response)["models"]
    gpu = next((row for row in state if row.get("name") == model), {})
    if not result.get("response", "").strip() or not gpu.get("size_vram", 0):
        raise RuntimeError(f"pinned model {model} did not produce output on GPU")
    return {"model": model, "size_vram": gpu["size_vram"], "eval_tokens": result.get("eval_count")}


def main():
    ROOT.mkdir(mode=0o700)
    checkout = ROOT / "checkout"
    checkout.mkdir()
    with tarfile.open(CAPSULE) as src:
        src.extractall(ROOT, filter="data")
    gpu = run("nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader",
              capture_output=True, text=True).stdout.strip()
    if "T4," not in gpu and "L4," not in gpu:
        raise RuntimeError("expected exactly the approved T4 or L4 accelerator")
    print(gpu, flush=True)
    cuda = run("nvidia-smi", capture_output=True, text=True).stdout.splitlines()[:4]
    preflight = run(sys.executable, "-I", "-B", str(URL), "verify", "--dataset", "fresh",
                    cwd=checkout, capture_output=True, text=True)
    if json.loads(preflight.stdout)["evaluation_gate"] != "ready":
        raise RuntimeError("shipped pin preflight is not ready")
    tar = ROOT / "ollama.tar.zst"
    print("Downloading pinned Ollama Linux runtime", flush=True)
    run("curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2", "--max-time", "420",
        "--output", str(tar), OLLAMA)
    with tar.open("rb") as file:
        checksum = hashlib.file_digest(file, "sha256").hexdigest()
    if checksum != OLLAMA_SHA:
        raise RuntimeError("Ollama release digest mismatch")
    BIN.parent.parent.mkdir()
    deps = ROOT / "extract-deps"
    run(sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-deps",
        "--only-binary=:all:", "--target", str(deps), "zstandard==0.25.0", timeout=90)
    sys.path.insert(0, str(deps))
    import zstandard

    with tar.open("rb") as compressed:
        with zstandard.ZstdDecompressor().stream_reader(compressed) as expanded:
            with tarfile.open(fileobj=expanded, mode="r|") as archive:
                archive.extractall(BIN.parent.parent, filter="data")
    tar.unlink()
    with (ROOT / "ollama.log").open("w") as log:
        server = subprocess.Popen([BIN, "serve"], env=ENV, stdout=log, stderr=log, start_new_session=True)
    for _ in range(30):
        try:
            model_inventory()
            break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError("Ollama never accepted local requests")
    cfg = json.loads(URL.with_name("runner_config.json").read_bytes())
    smokes = []
    for spec in cfg["models"].values():
        print("Pulling " + spec["endpoint_tag"], flush=True)
        run(str(BIN), "pull", spec["endpoint_tag"], env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=600)
        if model_inventory().get(spec["endpoint_tag"]) != spec["digest"]:
            raise RuntimeError("Colab model digest differs from the frozen protocol")
        smokes.append(gpu_smoke(spec["endpoint_tag"]))
    run_manifest = json.loads((RUN / "run.json").read_bytes())
    receipt = {"gpu": gpu, "cuda": cuda, "ollama_release_sha256": checksum,
               "models": model_inventory(), "gpu_smokes": smokes, "commit": run_manifest["git_head"], "ollama_pid": server.pid}
    SETUP.write_text(json.dumps(receipt) + "\n")
    print("Pinned inputs and inference runtime verified", flush=True)

main()
