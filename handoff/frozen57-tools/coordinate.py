from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tarfile
import tempfile
import time

ROOT = Path.cwd()
WORK = ROOT / "build/runtime-preflight"
RUN = ROOT / "build/fresh-policy-eval/runs/approved-2026-12-11"
SWARM = Path.home() / ".t3/swarm"
CLI = Path.home() / "Projects/engineering-workbench/.local/providers/colab-cli/0.8.0/bin/colab"
NAME = "transfer-frozen-57-dec11"
DEADLINE = 9000

def colab(*args, timeout=60, output=False):
    return subprocess.run([str(CLI), *args], check=True, timeout=timeout, text=True,
                          stdout=subprocess.PIPE if output else None, stderr=subprocess.PIPE if output else None).stdout

def parse_usage():
    out = colab("usage", output=True)
    balance = re.search(r"Current balance:\s*([0-9.]+)", out)
    active = re.search(r"Active assignments:\s*(\d+)", out)
    rate = re.search(r"Usage rate:\s*([0-9.]+)", out)
    if not balance or not active or not rate:
        raise ValueError("could not verify Colab balance, active session count and rate")
    return {"balance": float(balance[1]), "active": int(active[1]), "rate": float(rate[1])}

def note(detail):
    for name, sql, bind in (
        ("florida-transfer-rules-engine.db", "INSERT INTO events (task_id,detail) VALUES (?,?)", (8, detail)),
        ("fused-rmsnorm-cuda.db", "INSERT INTO events (kind,subject,detail) VALUES (?,?,?)",
         ("colab", "transfer-frozen-57", detail)),
    ):
        with sqlite3.connect(SWARM / name, timeout=20) as ledger:
            ledger.execute(sql, bind)

def capsule():
    head = subprocess.check_output(["git", "rev-parse", "--short=8", "HEAD"], text=True).strip()
    source = WORK / f"capsule-{head}.tar.gz"
    result = WORK / f"inference-{head}.tar.gz"
    tmp = Path(tempfile.mkdtemp(prefix=f"upload-{head}-", dir=WORK))
    with tarfile.open(source) as tar:
        tar.extractall(tmp / "checkout", filter="data")
    rel = RUN.relative_to(ROOT)
    outputs = tmp / "checkout" / rel
    outputs.mkdir(parents=True)
    for name in ("run.json", "retrieval.json"):
        (outputs / name).write_bytes((RUN / name).read_bytes())
    (tmp / "approval.json").write_bytes((WORK / "operator-approval.json").read_bytes())
    with tarfile.open(result.with_name(tmp.name + ".tar.gz"), "x:gz") as tar:
        for leaf in sorted(tmp.iterdir()):
            tar.add(leaf, arcname=leaf.name)
    return result.with_name(tmp.name + ".tar.gz")

def session(before, payload, adopt=False):
    deadline = time.monotonic() + DEADLINE
    started = False
    try:
        if not adopt:
            colab("new", "-s", NAME, "--gpu", "T4", timeout=120)
        started = True
        after = parse_usage()
        note("Transfer Colab session allocated " + json.dumps(after))
        if after["active"] != 1 or after["rate"] <= 0 or after["rate"] * DEADLINE / 3600 > 24:
            raise ValueError("Colab session would exceed approved runtime or unit constraints")
        colab("upload", "-s", NAME, str(payload), "/content/transfer-inference.tar.gz")
        for script in ("colab-setup.py", "colab-generate.py"):
            colab("upload", "-s", NAME, str(WORK / script), "/content/" + script)
        colab("ssh", "-s", NAME, "--", "python3", "/content/colab-setup.py", timeout=1700)
        colab("download", "-s", NAME, "/content/transfer-runtime-setup.json", str(WORK / "runtime.json"))
        attempt = SWARM / "transfer-colab" / "frozen57-attempt.json"
        attempt.parent.mkdir(exist_ok=True)
        with attempt.open("x") as marker:
            json.dump({"started_utc": datetime.now(timezone.utc).isoformat(), "session": NAME,
                       "head": json.loads((WORK / "runtime.json").read_bytes())["commit"], "before": before}, marker)
        note("Transfer frozen 57 one-shot generation invoked")
        try:
            colab("ssh", "-s", NAME, "--", "python3", "/content/colab-generate.py",
                  timeout=max(60, round(deadline - time.monotonic() - 120)))
        finally:
            for remote in ("transfer-frozen-status.json", "transfer-frozen-results.tar.gz"):
                try:
                    colab("download", "-s", NAME, "/content/" + remote, str(WORK / remote))
                except (subprocess.SubprocessError, OSError):
                    note(f"Transfer Colab could not recover {remote}")
    finally:
        if started:
            colab("stop", "-s", NAME, timeout=120)
        after = parse_usage()
        note("Transfer Colab ended " + json.dumps({"before": before, "after": after,
             "unit_delta_displayed": round(before["balance"] - after["balance"], 2)}))

def main():
    os.umask(0o077)
    if (SWARM / "transfer-colab/frozen57-attempt.json").exists():
        raise RuntimeError("frozen generation already invoked; refusing a second attempt")
    payload = capsule()
    expiry = time.monotonic() + 3600
    noted = False
    while time.monotonic() < expiry:
        with (SWARM / "colab-primary.lock").open("r+") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                before = parse_usage()
                sessions = colab("sessions", output=True, timeout=45)
            except (BlockingIOError, subprocess.SubprocessError, ValueError):
                before = None
            if before is not None and before["active"] == 0 and not re.search(r"\[[^]]+\].*Hardware:", sessions):
                if before["balance"] < 573.5:
                    raise RuntimeError("stop at 90% of 250-unit round budget")
                note("Transfer Colab preallocation (SSH and pinned zstd extraction) " + json.dumps(before))
                session(before, payload)
                return
        if not noted:
            note("Transfer waiting for the shared runtime ledger before provisioning; no second allocation")
            noted = True
        time.sleep(90)
    raise RuntimeError("no exclusive Colab runtime became available within one hour")

main()
