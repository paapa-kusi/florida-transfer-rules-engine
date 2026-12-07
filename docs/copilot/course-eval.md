# Course ranking benchmark

Real course-ranking results remain unmeasured. The UF Warrington prerequisite tables provide public citations for a named program. Their catalog-year coverage and processing permission remain unresolved, and the tables do not supply adjudicated no-equivalent outcomes. A bounded USF public lookup provides explicit no-equivalent records and two retrospective catalog join examples. It supplies one receiving institution and no complete dated candidate pool. The source inventory records the evidence and reuse limits. [USF sample and join audit](equivalency-data-gaps.md#december-2026-public-lookup-audit) [Course data inventory](data-inventory.md)

## Cohort and leakage audit

`copilot.course_eval.preflight` accepts a typed `Benchmark` containing artifact receipts, course records, and labeled queries. Use one outcome definition per cohort, such as credit equivalence or a particular kind of prerequisite applicability. Record each query’s receiving institution, program, catalog year, decision cutoff, candidate set, and reviewed evidence locator. Artifact receipts carry a publisher URL, version, SHA-256, verified availability date, and a rights reference authorizing the intended processing. The harness validates the declarations and cross-references. Reviewers are responsible for checking the referenced evidence, rights, and captured artifact digests.

- Freeze each candidate set before applying the query labels. The benchmark requires at least six candidates from the receiving institution and catalog year, including every reviewed equivalent for that pool. Record how the pool was built, how many catalog rows were eligible, and why any courses were excluded. Removing candidates after inspecting labels changes the task.
- Use `reviewed-positive` with one or more adjudicated equivalent IDs. Use `explicit-no-equivalent` only when reviewed evidence establishes the absence of an equivalent in the scoped pool. Unlisted courses and missing evidence remain unlabeled and outside evaluation. A reviewed-positive development query and positive holdout queries in two distinct sending-course families are structural minimums.
- Put every sending and candidate course attached to a query into its split’s audit. Reject cross-split overlap in normalized institution, catalog starting year, canonical course family, course ID, or exact normalized title and description after masking codes. A cohort from one receiving institution cannot pass. Use stable institution aliases and canonical families spanning renumberings and related versions. Review near-duplicate descriptions and check family assignments before freezing. The automated audit cannot detect model pretraining contamination or semantic paraphrases.
- Record the preflight digest before tuning or evaluating the holdout. It covers normalized JSON serialization of the supplied receipts, courses, queries, labels, and candidate pools, and is independent of the top-level record order. Pass the previously recorded digest to `evaluate`. Keep reference labels and permitted source text in separately controlled inputs to the evaluation runner until development choices are fixed. A digest detects changes to the supplied benchmark. Access control and independent adjudication are responsibilities of the evaluation procedure.

## Running the comparison

Pass a rights-cleared `Benchmark` and a sequence of `Method(name, rank, pin)` configurations to `evaluate(benchmark, methods, expected_digest=frozen_digest)`. Register `Method("bm25", bm25, code_revision)` for the reference. Use `make_retriever("embedding", encoder)` or `make_retriever("hybrid", encoder)` for cosine retrieval or reciprocal-rank fusion. Use `rerank(first_stage, score_pairs, depth=...)` to reorder the first-stage prefix with a local cross-encoder. A zero-shot method supplies its own local callback returning `Ranking(indices, no_equivalent=...)`. Pin the model weights, prompt or adapter revision, truncation, rerank depth, decision threshold, runtime, device, cache policy, and any warmup. Verify pins in the method setup. Use identical holdout queries and pools for every method in a comparison.

Each callback receives only the sending course text and an ordered tuple of candidate text. Text uses the title, description, and optional credit count after removing the record’s catalog code and common Florida course-code patterns. Review other embedded identifiers during ingestion. The callback returns unique zero-based positions. It can leave candidates unranked. Candidate ordering is deterministic and independent of the attached labels. Credits, course descriptions, and similarity scores do not establish policy or admission decisions.

| Output | Definition |
| --- | --- |
| P@1 | Fraction of positive holdout queries with a reviewed equivalent in the first position |
| MRR | Mean reciprocal position of the first reviewed equivalent on positive holdout queries. Misses contribute zero. |
| R@5 | Mean fraction of each positive query’s reviewed equivalents retrieved in the first five positions |
| Ranking intervals | 95% percentile intervals over 10,000 draws, sampling sending-course families with replacement. A named `bm25` method also produces deltas on the same per-query resamples. Small cohorts and point intervals warrant caution. |
| Open set | Explicit no-equivalent label count, decision coverage, no-equivalent recall and positive acceptance. Rates require explicit no-equivalent labels and a decision from the method on every query. The lexical, dense, hybrid, and cross-encoder adapters supply rankings only. |
| Latency | p50 and p95 wall-clock milliseconds for one sequential callback per holdout query. Includes first-stage ranking and model requests performed inside the callback. Excludes preflight, blind text preparation, output validation, and scoring. |

The in-process ranker interface assumes trusted, local evaluation code. Save environment and method settings alongside each aggregate report. Run `python3 -B -m unittest discover -s tests -p 'test_copilot_course_eval.py'` for fictional invariants covering rights, cutoff, split overlap, model inputs, paired metrics, decision availability, and invalid output.

## Local model options

The installed Ollama `qwen2.5:7b` completion model at digest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` returned HTTP 501 to a CPU-only `/api/embed` capability probe. It remains a candidate for a pinned local zero-shot callback. The Qwen3 0.6B embedding and reranking checkpoints are Apache-2.0 candidates for CPU evaluation. Their local runtime and cost remain unmeasured. [Qwen3 Embedding model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B), [Qwen3 Reranker model card](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)

On December 6, 2026, a local smoke check used Apache-2.0 `nomic-embed-text:v1.5` at digest `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`. Ollama verified the pulled layers and `LocalModel.check_pin()` matched the manifest. CPU-only inference returned four 768-dimensional vectors. `make_retriever("embedding", model)` returned `(1, 0, 2)` for one development question and three paraphrased UF Registrar passages. Position 1 was the expected visiting-course passage. This was a capability check with zero course-equivalence labels or evaluation holdout queries. [Ollama distribution](https://ollama.com/library/nomic-embed-text), [Nomic model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5), [UF visiting students](https://registrar.ufl.edu/registration/visiting-students/), [UF transferring credits](https://registrar.ufl.edu/registration/transfer-credits)

Run the same smoke against the pinned model in an existing local Ollama instance.

```sh
python3 -B - <<'PY'
from copilot.course_eval import make_retriever
from copilot.ollama import LocalModel

class Nomic(LocalModel):
    def encode(self, texts):
        query, *documents = texts
        response = self._request("embed", {
            "model": self.name,
            "input": [f"search_query: {query}", *(f"search_document: {text}" for text in documents)],
            "truncate": False, "keep_alive": 0,
            "options": {"num_gpu": 0, "num_ctx": 512},
        })
        return response["embeddings"]

model = Nomic("nomic-embed-text:v1.5", "0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f")
model.check_pin()
rank = make_retriever("embedding", model)
result = rank("Who determines whether a visiting course counts toward my UF degree?", (
    "UF requires final official transcripts from institutions the student attended.",
    "The student’s UF college determines how a visiting course would apply to the degree, and adviser approval should come before enrollment.",
    "Florida’s statewide numbering system helps identify equivalent public-college courses.",
))
print(result.indices)
assert result.indices[0] == 1
PY
```

The next course-ranking run needs rights-cleared mappings and catalog text with verified availability covering disjoint institutions and years. Freeze one reviewed cohort as soon as that evidence is available. Report ranking metrics on the positive cohort and open-set availability against the supplied explicit decisions.

When a ranker supplies a probability for no equivalent on every held-out query, the scorer reports AUROC, average precision (step-wise PR area), and ECE over ten equal-width probability bins. It withholds those metrics when either class is absent. The optional precision operating point is chosen from development predictions only. It maximizes accepted development coverage subject to the requested lower Wilson precision bound, then measures precision and coverage on the unchanged holdout. A supplied confidence is the estimated chance that an equivalent exists. The precision result checks whether the first-ranked course was among the reviewed equivalents. No threshold or calibration result has been measured on real course decisions.
