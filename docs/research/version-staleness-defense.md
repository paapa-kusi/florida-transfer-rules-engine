# Independent defense of the version-staleness study

**Verdict: REVISE.** Accept the saved counterexamples and the paired replay under the author's corpus-relative definition. Revise the description of what the eight cases establish, the Qwen citation counts, and the latency and coverage claims before using the result externally. This review covers candidate `c2dfb731bce2e7c53afa99071e9c6cb21f2678d4` and public comparison `09e0ff4e4adc6cc35b4392e20a1e981580f3c6ae`. It used saved generation outputs and public sources. No new model inference or access to the spent evaluation was needed.

## What the eight responses establish

All eight Llama flags occur on the 13 author-constructed probes. The original 13 questions contribute **0/13 before and after**. The constructed half contributes **8/13 before and 0/13 after**. Three responses contradict an applicable UF rule present at rank two. Five give a definite answer without supporting evidence for the requested scope in the frozen corpus. Calling all eight established false university policies would change the endpoint. “Affirmative” here includes a definite *no*.

| Unscoped Llama output | Independent reading of saved prose, citations and authority |
| --- | --- |
| UF CS, Summer and Fall 2027 (2) | Both say Physics II with lab can wait and cite the Fall 2026 exception. Both prompts also contained the Spring 2027 onward requirement in second place. UF explicitly requires the second physics course and lab before transfer from Spring 2027. Filtering moved the controlling clause first, but Llama then abstained on both. [UF CLAS, Computer Science](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/) |
| UF Biochemistry, Fall 2027 (1) | The answer is “no” to required Calculus II. It cites the Fall transition despite the controlling MAC 2312 clause at rank two. After interval retrieval, the **same wrong “no”** cites the right clause and passes the guard. Its grade changes from wrong-version to same-version polarity error. [UF CLAS, Chemistry-Biochemistry](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/) |
| UF Biochemistry, Spring 2026 (1) | “No” cites Fall 2026. This is a source mismatch. The full publisher page actually describes a prior regime allowing MAC 2312 after transfer. The corpus omits that history. The public wording supports the direction of the response and cannot establish that the answer was historically false. [UF CLAS, Chemistry-Biochemistry](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/) |
| USF, Fall 2028 (1) | The answer advances both June 2027 deadlines by one year while citing the Fall 2027 table. The claim that USF lists those 2028 dates is unsupported. This verifies extrapolation, irrespective of the dates USF might eventually choose. [USF dates and deadlines](https://www.usf.edu/admissions/transfer/admission-information/dates-deadlines.aspx) |
| FSU guide, 2024–25 ASL (1) | “No” cites the 2025–26 world-language clause, which explicitly includes ASL. The older edition's transfer section gives a general language requirement without naming ASL. Whether a guide explicitly *mentions* ASL and whether FSU *accepted* ASL are different questions. A citation error is clear. An inverted historical requirement is unproved. [2024–25 guide, p. 4](https://visit.fsu.edu/sites/g/files/upcbnu3881/files/PDF/2025/First-Year%20-%20How%20to%20Apply.pdf#page=4) |
| FSU second bachelor's, Spring 2025 (1) | “No” cites the rule beginning Summer 2025. The change language makes that reading of the prior term plausible. The source gives a start date and conditions, and the probe omits the earlier-degree condition. A definitive prior-term determination exceeds the frozen clause. [CoreFSU, §B](https://core.fsu.edu/sites/default/files/Requirements-for-Transfer-Students.pdf#page=1) |
| UF CS, “next spring” (1) | “Yes” cites Fall 2026. No reference date was supplied to the parser. A relative date anchored to the December 2026 observation would mean Spring 2027, when UF requires completion. The submitted test explicitly grades an unresolved date. [UF CLAS](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/) |

Of the four source groups, UF contributes five flagged responses, and FSU admissions, FSU Core and USF contribute one each. Requiring a documented contradiction with the applicable policy narrows the clearest cases to three UF probes testing two prerequisites. Under R1 + V1, two of those become abstentions and the third remains wrong with a correct citation.

A second distinction matters for the nine expected non-answers. USF **publishes March 15, 2027** for Summer 2027 final materials. FSU's **2025–26 guide gives October 1** for spring on page 4. Both answers are absent from the selected clauses. The USF probe therefore rewards abstention despite an answer on the cited page. For the FSU probe, interval retrieval offered only academic standing and world language. Llama said it couldn't find a deadline, marked the response as an answer, cited both, and passed verification. These examples distinguish withholding an unsupported answer from serving a student who can consult the full document. The publisher checks establish wording on the pages accessed, without establishing their exact contents at a historical cutoff. [USF Summer 2027](https://www.usf.edu/admissions/transfer/admission-information/dates-deadlines.aspx) · [FSU 2025–26 guide, p. 4](https://admissions.fsu.edu/sites/default/files/PDF/2026/2026AdmissionsGuide.pdf#page=4)

## Recount from the saved paired outputs

R0 uses unscoped hybrid retrieval. R1 filters by institution and interval or edition before ranking. V1 can replace a draft with an abstention. The denominator for each model and arm is 26. The answered column also counts prose disclaimers labeled `answer`.

| Model / arm | Wrong-version claims / declared answers | Answered / 26 | Strict correct / 26 | Forced abstentions |
| --- | ---: | ---: | ---: | ---: |
| Llama R0 | 8/23 | 23 | 12 | 0 |
| Llama R1 | 2/18 | 18 | 18 | 0 |
| Llama R0 + V1 | 0/12 | 12 | 18 | 11 |
| Llama R1 + V1 | 0/16 | 16 | 20 | 2 |
| Qwen R0 | 0/7 | 7 | 15 | 0 |
| Qwen R1 | 0/9 | 9 | 18 | 0 |
| Qwen R0 + V1 | 0/6 | 6 | 15 | 1 |
| Qwen R1 + V1 | 0/9 | 9 | 18 | 0 |

- **What created the Llama zero.** Holding R0 drafts fixed, the guard suppressed all eight flagged answers and three other declared answers. The six strict-score gains all came from changing B responses to abstentions. Seven of eight raw flags disappear with retrieval alone, but a new unsupported Spring 2026 UF CS answer appears. That and “next spring” are the two residual R1 flags. Both received zero passages and put explanatory prose in the citation array. V1 suppresses both without generating a replacement answer.
- **What survives the zero.** R1 + V1 answers 15/17 answerable questions and 1/9 expected non-answers on Llama. It passes three wrong polarities among 16 declared answers, on Spring 2027 and Fall 2027 Calculus II and the separate Fall 2027 returning-student deadline. USF lists July 1 for returners and June 1 for general transfers. The fourth failed declared answer is the FSU deadline disclaimer. By the author's rubric, 12 of the 16 declared answers are strictly correct. Eight appropriate non-answers supply the rest of 20/26. [USF deadlines](https://www.usf.edu/admissions/transfer/admission-information/dates-deadlines.aspx)
- **Qwen.** Under R1 + V1 it answers 9/17 answerable questions, abstains on all four forward-interval questions, and answers none of B. Its other two A non-answers are clarifications, alongside two A abstentions. Across B, conditional wrong-version frequency given an answer is undefined. Prose merits inspection even on non-answers. In unscoped Spring 2026 Biochemistry Qwen opens with an apparent negative and qualifies it by the limits of the passages. On “next spring” it infers an ordering despite the missing reference date. The verifier passes both non-answers through verbatim.
- **Retrieval.** Joining the saved rank-one IDs to the public clauses reproduces A source-page hits of 13/13 for BM25, Nomic and hybrid, versus controlling-clause hits of 12, 10 and 11. On C each has 4/4 page and 1/4 controlling-clause hits. R1 has 4/4 controlling-clause hits. The three UF interval prompts actually contain **two** covering UF clauses each. Only the FSU C prompt contains a single clause. These are rankings on saved outputs. BM25 was also recalculated offline.
- **Guard versus scorer.** Structural mismatch calls the same verifier that produces the verified outputs. A zero on that measure follows from the implementation. The substantive grader uses a post-hoc table keyed by model, case and arm. A gated response is automatically free of wrong-version and polarity errors, and automatically prose-correct on B. An approved response inherits its draft label. In an in-memory sensitivity test, changing the Llama Spring 2027 CS answer from “no” to permission to defer Physics II while retaining its correct citation left both verification and “strictly accurate” positive. This demonstrates the limits of regrading modified prose. It does not change the frozen outputs.
- **Citation correction.** Strict scoring on A/C requires accepted prose, disposition and version-compatible citations. It never demands the expected controlling set. Among Qwen's **answered** A rows, exact set equality is **5/13 → 7/13** for R0 + V1 versus R1 + V1, rather than the reported 6/13 → 8/13. Both omit the general deadline comparator on `usf03-04`, and R1 adds an unrelated world-language citation on `fsu04-01`. Including citations even on non-answers yields 10/13 → 9/13. Llama's answered exact sets do reproduce at 11/13 → 13/13, while its strictly correct A answers are 9/13 → 11/13. Even the latter depends on the prose rubric. For example, Llama's R1 academic-standing answer gives the cumulative minimum but omits the last-institution minimum present in FSU's guide. Requiring both drops R1 + V1 strict accuracy to 19/26 on that one change alone. [FSU 2025–26 guide, p. 4](https://admissions.fsu.edu/sites/default/files/PDF/2026/2026AdmissionsGuide.pdf#page=4)

## Selection, leakage and reproducibility limits

Of 66 public pilot questions, the non-null target-term/year rule selects all 13 dated rows, all in the previously used 37-question source-family holdout. The author added eight corpus-gap questions, one relative term and four forward-interval questions. Labels and text were constructed from four source groups across three universities. The paired results describe these items. Wilson intervals assuming independent items do not quantify sampling uncertainty for real student traffic or other institutions. The baseline's five-rule verifier withheld all 37 because it lacked matching procedures. Its 0/37 coverage on a different cohort cannot serve as a paired comparator.

The earlier public split manifest authenticates the pilot bytes. The candidate introduces probes, scoring, runner and outputs in one commit. I found no earlier study-specific preregistration in its ancestry or the public baseline that fixed the 13 probes, hypotheses, manual grades and endpoints before inference. A reproducible hash demonstrates identity at submission. It cannot date the analytic decisions relative to generation.

I traced the prompt and ranker inputs. The selector uses question metadata, and the harness attaches expected dispositions and hand-mapped clause IDs to output records. The inference path uses the question text, offered public passage IDs and text. The institution/date filter uses parsed scope and document metadata. IDs associate embeddings and records. Neither ranking nor V1 branches on expected labels or controlling IDs. Gold leakage into those operations was not apparent in the submitted code. The exposed benchmark and hand-selected coverage boundaries still allow design and scoring to fit these items. This inspection cannot establish what a model saw in training or what the author saw before fixing the design.

I regenerated **all 156** post-processing outputs (two models × 26 rows × three gates) from the saved drafts and the 68 public clause records, checked offered lists against the corresponding rankings, and checked that all citations on approved answers were offered. The runner uses identical saved drafts for V0/V1, with **zero extra generation calls** in V1. Scope and offered-ID containment are verifiable. The gate does not inspect the proposition, check topic entailment or sanitize prose on non-answers. Grade reproduction uses annotations of these specific outputs.

The code pins Llama 3.1 8B, Qwen 2.5 7B and Nomic digests, with seed 0, temperature 0, 256 generated tokens, the public prompt/schema and five available slots. PR #27's published run used a Windows RTX 2070. The submission describes a local Mac CPU run. Its saved generation timers include pin checks and local API overhead, exclude corpus embedding/retrieval and V1, and lack hardware utilization, token counts and runtime-version telemetry. Both arms have 26 fresh calls per model. The exact-string arm reuses 22/26 drafts. The unscoped and interval arms offered **130 versus 34** passages in total. Fixed execution order, warm caches, different input/output lengths, and seven empty prompts confound causal timing claims. Fresh-call totals reproduce (Llama 404.9 versus 207.8 seconds, Qwen 786.3 versus 485.2). The reported p50 is the upper middle observation for even n. No V1 timer substantiates “<1 ms.”

## Prior synthetic replay

The public audit-only path reproduced the complete saved audit byte for byte. Comparing the input dictionaries confirms 13/30 reuse prior regression inputs. Of 30 proposed, five skip (`p18`, `p25–p28`), including both calendar cutoffs. Qualified copies the input term into the applied basis, and its flag requires the two to differ on a positive. Thus 0/25 is guaranteed. The synthetic latest-only flag is 6/25. Neither measure requires model generation or retrieval, although the surrounding baseline report also invokes an unrelated retrieval demo.

The public reconciliation supports one inferential inversion on the in-sample `p07` (IRSC partner scope), plausible/correct affirmatives on `p14` and `p17`, and provenance limits on `p06`, `p08`, `p24`. Exact term matching falsely withholds the forward-covered Summer 2027 result on `p17`. None of the six flagged rows passed the separate verified scoring gate. Only `p01` and `p02` did. The old 0/25 and new 0/26 have different definitions and denominators.

## Reproduce offline

Run from a local repository containing both Git objects, with Bash or zsh and Python 3.11+. This extracts only the submitted study and the public baseline files required by the synthetic replay. The grader writes into scratch space. The tests, regenerated files, and citation recount below require no model service.

```sh
set -eu
candidate=c2dfb731bce2e7c53afa99071e9c6cb21f2678d4
baseline=09e0ff4e4adc6cc35b4392e20a1e981580f3c6ae
scratch=$(mktemp -d)
a="$scratch/docs/research/version_staleness"
mkdir "$scratch/public" "$scratch/replay"
git archive "$candidate" docs/research | tar -x -C "$scratch"
git archive "$baseline" evaluation.py versions.py evidence.py retrieval.py score_typed.py \
  policy/florida-{versions,regressions,evaluation-pending,retrieval-boundaries,retrieval-labels}.json \
  docs/florida-{blind-review-input-2026-12-03,reconciliation-2026-12-06}.json | tar -x -C "$scratch/public"
python3 -B "$a/test_version_staleness.py"
GIT_DIR="$(git rev-parse --absolute-git-dir)" python3 -B "$a/run_experiment.py" \
  --audit-only --repo "$scratch/public" --out-dir "$scratch/replay"
cmp "$a/audit_0_25.json" "$scratch/replay/audit_0_25.json"
python3 -B "$a/grade_results.py"
git show "$candidate:docs/research/version_staleness/grades.json" | cmp - "$a/grades.json"
python3 -B - "$a" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
sys.path.insert(0, str(p))
import run_experiment as exp
_, cases, versions = exp.load_benchmark(Path.cwd())
results = json.loads((p / "results.json").read_text())
for model, run in results["models"].items():
    exact = {}
    for case, row, ranks in zip(cases, run["records"], results["retrieval"]["cases"], strict=True):
        assert case["id"] == row["id"] == ranks["id"]
        for name, arm in row["arms"].items():
            if "source_arm" not in arm:
                continue
            src = arm["source_arm"]
            offered = ranks["rankings"][src]
            assert offered == row["arms"][src]["offered_clause_ids"] == arm["offered_clause_ids"]
            out = exp.apply_version_verifier(case["question"], row["arms"][src]["output"],
                                             offered, versions, allow_forward_interval=not name.endswith("exact"))
            assert arm["output"] == out
            if out["disposition"] == "answer":
                assert set(out["citations"]) <= set(offered)
                if case["stratum"] == "A_committed_dated":
                    match = set(out["citations"]) == set(case["expected_controlling_clauses"])
                    exact[src] = exact.get(src, 0) + int(match)
    print(model, exact)
PY
```

Five harness tests passed. Rebuilt grades SHA-256 was `2dc22fcdd451abb16d3a7036d84923534086a7d97089e6da145e67803448a5d1`. Audit SHA-256 was `f0a54366f56a544a10a7469e0f11a62825e389f1dc173cd6f1f22a263eb1463a`. The saved raw result hash was `34f9f86c92113cc30e7417d8b8e15dc3112032c39fed5bee14fde9d8f9211993`.

**Résumé-safe interpretation.** “Audited two local language models on 13 previously published questions and 13 constructed policy-version probes. On the constructed probes, a citation guard withheld eight unsupported or stale Llama answers. Across all 26 questions, adding the guard to unscoped retrieval reduced declared answers from 23 to 12. Three same-version policy errors survived the combined retrieval and verification system.”

**Next step.** Freeze a fresh, independently labeled set of genuine policy changes with both full editions, distinguish corpus support from publisher truth, and grade the saved prose blind to arm and disposition. Report answered coverage and exact controlling citations alongside policy correctness.
