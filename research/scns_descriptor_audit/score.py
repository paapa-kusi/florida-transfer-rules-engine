"""Score H1 (identity prediction) and build the blinded H2 adjudication set.

Usage: .venv/bin/python -I research/scns_descriptor_audit/score.py
Inputs: build/research/scns-descriptor-audit/eligible.json, pinned MiniLM ONNX.
Outputs (local, gitignored): predictions.json, adjudication-blind.json, adjudication-key.json, h1.json
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import re
import sys
import time

import numpy as np
import onnxruntime as ort
from rank_bm25 import BM25Okapi
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
import records as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "research" / "scns-descriptor-audit"
MODEL = ROOT / "build" / "research" / "models" / "all-MiniLM-L6-v2"
MODEL_PINS = {"model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
              "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"}
SEED = 20261208
CAP = 40


def wilson(k, n, z=1.959964):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class Encoder:
    def __init__(self):
        for name, digest in MODEL_PINS.items():
            assert sha256((MODEL / name).read_bytes()).hexdigest() == digest, name
        self.tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
        self.tokenizer.enable_truncation(256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.session = ort.InferenceSession(str(MODEL / "model.onnx"), options, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.session.get_inputs()}

    def encode(self, texts, batch=32):
        vectors = []
        for start in range(0, len(texts), batch):
            encoded = self.tokenizer.encode_batch(texts[start:start + batch])
            ids = np.array([e.ids for e in encoded], dtype=np.int64)
            mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros_like(ids)
            hidden = self.session.run(None, feed)[0]
            pooled = (hidden * mask[..., None]).sum(1) / np.clip(mask.sum(1, keepdims=True), 1e-9, None)
            vectors.append(pooled / np.linalg.norm(pooled, axis=1, keepdims=True))
        return np.vstack(vectors)


def rank_of_gold(scores, gold_index):
    """1 + number of candidates scoring >= gold (ties count against the model)."""
    gold = scores[gold_index]
    return 1 + sum(1 for i, s in enumerate(scores) if i != gold_index and s >= gold)


def evaluate(direction, eligible, shared, vectors, bm25, index):
    source, target = direction
    by_prefix = defaultdict(list)
    for key in sorted(eligible[target]):
        by_prefix[key.split("|")[0]].append(key)
    rows = []
    for key in shared:
        pool = by_prefix[key.split("|")[0]]
        if len(pool) < 2:
            continue
        gold = pool.index(key)
        query_vector = vectors[(source, key)]
        dense = [float(query_vector @ vectors[(target, k)]) for k in pool]
        all_bm25 = bm25.get_scores(tokens(R.model_text(eligible[source][key])))
        lexical = [float(all_bm25[index[(target, k)]]) for k in pool]
        row = {"key": key, "prefix": key.split("|")[0], "pool_size": len(pool)}
        for arm, scores in (("bm25", lexical), ("minilm", dense)):
            rank = rank_of_gold(scores, gold)
            top = R.unique_top_index(scores)
            row[arm] = {"rank": rank, "top1": rank == 1, "chosen": pool[top] if top is not None else None,
                        "gold_score": scores[gold], "chosen_score": max(scores)}
        rows.append(row)
    return rows


def summarize(rows):
    n = len(rows)
    out = {"queries": n, "prefixes": len({r["prefix"] for r in rows}),
           "chance_top1": sum(1 / r["pool_size"] for r in rows) / n,
           "median_pool": sorted(r["pool_size"] for r in rows)[n // 2]}
    for arm in ("bm25", "minilm"):
        k = sum(r[arm]["top1"] for r in rows)
        out[arm] = {"top1": k, "top1_rate": k / n, "wilson95": wilson(k, n),
                    "mrr": sum(1 / r[arm]["rank"] for r in rows) / n}
    by_prefix = defaultdict(list)
    for r in rows:
        by_prefix[r["prefix"]].append(r["minilm"]["top1"] - r["bm25"]["top1"])
    groups = list(by_prefix.values())
    rng = random.Random(SEED)
    diffs = []
    for _ in range(2000):
        sample = [rng.choice(groups) for _ in groups]
        diffs.append(sum(map(sum, sample)) / sum(map(len, sample)))
    diffs.sort()
    out["minilm_minus_bm25"] = {"point": sum(map(sum, groups)) / n,
                                "prefix_bootstrap95": (diffs[49], diffs[1949])}
    return out


def chosen_type(gold_key, chosen_key):
    if chosen_key is None:
        return "tied_top_score"
    gp, gn, gs = gold_key.split("|")
    cp, cn, cs = chosen_key.split("|")
    if cn == gn and cs != gs:
        return "lab_lecture_partner"
    if abs(int(cn) - int(gn)) <= 10:
        return "nearby_number_sibling"
    return "other_same_prefix"


def write_blind_pairs(eligible, primary, errors):
    def seeded(rows):
        return sorted(rows, key=lambda r: sha256(f"scns-descriptor-audit-v1:{r['key']}".encode()).hexdigest())
    chosen_errors = seeded(errors)[:CAP]
    controls = seeded([r for r in primary if r["minilm"]["top1"]])[:len(chosen_errors)]
    items, key_rows = [], []
    for group, rows in (("error", chosen_errors), ("control", controls)):
        for r in rows:
            opaque = sha256(f"adj-v1:{r['key']}".encode()).hexdigest()[:10]
            a, b = eligible["IRSC"][r["key"]], eligible["HCC"][r["key"]]
            items.append({"id": opaque,
                          "course_A": {"title": R.mask_identifiers(a["title"]),
                                       "description": R.mask_identifiers(a["description"])},
                          "course_B": {"title": R.mask_identifiers(b["title"]),
                                       "description": R.mask_identifiers(b["description"])}})
            key_rows.append({"id": opaque, "key": r["key"], "group": group,
                             "chosen": r["minilm"]["chosen"], "choice_type": chosen_type(r["key"], r["minilm"]["chosen"])
                             if group == "error" else None})
    items.sort(key=lambda item: item["id"])
    (OUT / "adjudication-blind.json").write_text(json.dumps(items, indent=1, ensure_ascii=False))
    (OUT / "adjudication-key.json").write_text(json.dumps(key_rows, indent=1))
    return len(chosen_errors), len(controls)


def main():
    data = json.loads((OUT / "eligible.json").read_text())
    eligible, shared = data["eligible"], data["shared_identity_keys"]
    corpus_keys = [(inst, key) for inst in ("IRSC", "HCC") for key in sorted(eligible[inst])]
    texts = [R.model_text(eligible[inst][key]) for inst, key in corpus_keys]
    assert not any(re.search(r"\b[A-Z]{3} ?\d{4}", t) for t in texts), "course code leaked into model text"
    index = {item: i for i, item in enumerate(corpus_keys)}
    bm25 = BM25Okapi([tokens(t) for t in texts])
    encoder = Encoder()
    started = time.perf_counter()
    matrix = encoder.encode(texts)
    encode_seconds = time.perf_counter() - started
    vectors = {item: matrix[i] for i, item in enumerate(corpus_keys)}

    primary = evaluate(("IRSC", "HCC"), eligible, shared, vectors, bm25, index)
    secondary = evaluate(("HCC", "IRSC"), eligible, shared, vectors, bm25, index)
    predictions = json.dumps({"IRSC_to_HCC": primary, "HCC_to_IRSC": secondary}, indent=1, sort_keys=True).encode()
    (OUT / "predictions.json").write_bytes(predictions)

    h1 = {"input_eligible_sha256": sha256((OUT / "eligible.json").read_bytes()).hexdigest(),
          "predictions_sha256": sha256(predictions).hexdigest(), "model_pins": MODEL_PINS,
          "encode_seconds_cpu": round(encode_seconds, 2), "records_encoded": len(texts),
          "IRSC_to_HCC": summarize(primary), "HCC_to_IRSC": summarize(secondary)}
    errors = [r for r in primary if not r["minilm"]["top1"]]
    h1["IRSC_to_HCC"]["minilm_error_choice_types"] = Counter(
        chosen_type(row["key"], row["minilm"]["chosen"]) for row in errors
    )

    error_count, control_count = write_blind_pairs(eligible, primary, errors)
    h1["h2_sample"] = {"errors": error_count, "controls": control_count,
                       "blind_sha256": sha256((OUT / "adjudication-blind.json").read_bytes()).hexdigest()}
    (OUT / "h1.json").write_text(json.dumps(h1, indent=2))
    print(json.dumps(h1, indent=2))


if __name__ == "__main__":
    main()
