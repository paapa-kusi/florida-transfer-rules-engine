"""Admit sealed drafts and build a shuffled blind queue for offline scoring."""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import tarfile

ROOT = Path.cwd()
WORK = ROOT / "build/runtime-preflight"
RUN = ROOT / "build/fresh-policy-eval/runs/approved-2026-12-11"
PUBLIC = ROOT / "research/fresh_policy_eval"
MODELS = ("qwen2.5:7b", "llama3.1:8b")
SOURCES = ("CB", "R0", "R1")
GATES = ("R0+V1", "R1+V1", "R0+V1+V2", "R1+V1+V2")
FROZEN_HEAD = "3c7a088405e4048647c5699ca07db753dc75cb79"

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

def write(path, obj):
    with path.open("x") as handle:
        json.dump(obj, handle, indent=1)
        handle.write("\n")

def slug(model):
    return model.replace(":", "_")


def stage_drafts():
    status = read(WORK / "transfer-frozen-status.json")
    if status["return_codes"] != {"qwen": 0, "llama": 0}:
        raise ValueError("only a complete two-model attempt is eligible")
    with tarfile.open(WORK / "transfer-frozen-results.tar.gz") as archive:
        groups = [m for m in archive.getmembers() if m.name.startswith("drafts/")]
        permitted = {f"drafts/{slug(model)}/{arm}{suffix}" for model in MODELS
                     for arm in SOURCES for suffix in (".jsonl", ".manifest.json")}
        if {m.name for m in groups} != permitted or any(not m.isfile() for m in groups):
            raise ValueError("unexpected artifact names or types")
        if (RUN / "drafts").exists():
            raise ValueError("a retrieved draft set is already staged")
        archive.extractall(RUN, members=groups, filter="data")
    if read(WORK / "runtime.json")["commit"] != FROZEN_HEAD:
        raise ValueError("runtime fingerprint is not from the reviewed execution commit")
    for model in MODELS:
        for arm in SOURCES:
            path = RUN / "drafts" / slug(model) / (arm + ".jsonl")
            manifest = read(path.with_suffix(".manifest.json"))
            header, *rows = lines(path)
            if header["git_head"] != FROZEN_HEAD or header["model_label"] != model or header["arm"] != arm:
                raise ValueError("draft header violates the execution pin")
            if manifest["draft_sha256"] != sha(path) or not manifest["status"] == "complete" or len(rows) != 57:
                raise ValueError("draft hash or denominator does not match")
            if header["retrieval_sha256"] != sha(RUN / "retrieval.json"):
                raise ValueError("different retrieval inputs were used on the runtime")

def gate():
    runner = PUBLIC / "runner/fresh_runner.py"
    for model in MODELS:
        cmd = ["python3", "-I", "-B", str(runner), "gate", "--dataset", "fresh",
               "--run-dir", str(RUN), "--model", model]
        subprocess.run(cmd, check=True)
        subprocess.run([*cmd, "--v2"], check=True)

def record(row, arm, model, digest):
    output = row["output"] or {}
    fallback = row.get("raw_response") or ""
    return {"id": row["id"], "model": model, "arm": arm, "citation": output.get("citations", []),
            "declared_disposition": output.get("disposition"), "source_draft_sha256": digest,
            "prose": output.get("answer") or fallback, "failure": row.get("failure")}

def queue():
    question = {row["id"]: row["question"] for row in lines(PUBLIC / "questions.jsonl")}
    rows = []
    for model in MODELS:
        draft = RUN / "drafts" / slug(model)
        for arm in SOURCES:
            path = draft / (arm + ".jsonl")
            rows.extend(record(row, arm, model, sha(path)) for row in lines(path)[1:])
        for arm in GATES:
            blob = read(RUN / "gated" / slug(model) / (arm + ".json"))
            digest = sha(draft / (blob["source_arm"] + ".jsonl"))
            if len(blob["rows"]) != 57 or digest != blob["source_draft_sha256"]:
                raise ValueError("gated artifact does not share its unmodified draft parent")
            rows.extend(record(row, arm, model, digest) for row in blob["rows"])
    rng = random.Random(0)
    rng.shuffle(rows)
    visible, index = [], {}
    for number, row in enumerate(rows, 1):
        identifier = f"blind-{number:04d}"
        visible.append({"id": identifier, "question": question[row["id"]], "answer": row.pop("prose")})
        index[identifier] = row
    write(RUN / "blind-queue.json", visible)
    write(RUN / "score-index.json", index)
    write(RUN / "blind-review-sample.json", rng.sample(visible, round(0.20 * len(visible))))
    print(f"Blind rows {len(visible)}; no labels opened.")

if __name__ == "__main__":
    stage_drafts()
    gate()
    queue()
