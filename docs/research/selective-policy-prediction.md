# Can the Florida verifier release a useful answer at low risk?

**Idea.** Measure how much of this public QA cohort a fixed symbolic verifier can answer at a specified error rate when every release must have typed evidence for the exact question.

**Result.** The frozen router excluded all 37 holdout questions before consulting a model proposal. Under an answer-only policy, Qwen exposed one unsafe affirmative among 16 releases and Llama exposed two among 33. Neither observed operating point meets 5% risk at positive coverage.

## Retrospective preregistration, 2026-12-08

The original cohort has already been graded. This plan fixes the selectors before this analysis extracts holdout results. Geifman and El-Yaniv calibrate a reject rule for a fixed classifier using a separate i.i.d. labeled sample and binomial risk bounds. Florida's closest implementation freezes a gate on saved hybrid responses and requires a typed proposition, decision and evidence. Its published ablation asks how often unsafe affirmatives are emitted. Our narrower question is whether any policy restricted to this gate can attain positive release coverage with assessable conditional risk, and whether the public sample could substantiate a 5% risk target at one-sided 95% confidence. [Primary paper, NeurIPS 2017](https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) · [Florida ADR 0016](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/c8af3a6931c6aeb39ed83f9131742fe409d8e2fe/docs/adr/0016-headline-verifier-ablation.md)

**Frozen experiment.** For each actual Qwen and Llama saved hybrid arm, release (A) every valid answer disposition or (B) only an answer rendered by the existing typed gate. Withholding, clarification and generation failures contribute zero releases. Keep 29 development and 37 holdout question attempts per model, count each question once within an arm, and preserve failures and missing assessments. Compare the same model outputs across A and B. Compute coverage over planned attempts and conditional unsafe-affirmative risk over assessed released answers. Give bounds if aggregate marginals leave their overlap unresolved. With zero releases report undefined risk. Test whether any additional selector that can only remove gate releases could attain even one release. Use Gemini only with equivalent completed, graded hybrid data. Do not tune to the holdout.

**Sampling check.** Derive the minimum independent, error-free accepted sample for the prespecified target by inverting the binomial zero-event probability. Report the best-case bound even if all 37 are accepted, distinguish independent source groups from repeated questions/models, and keep any transport to future policy questions hypothetical. Compare the actual gate ceiling with the target and identify the observable result that would overturn it.

## Measured release coverage and conditional risk

**The five reviewed procedures cover 5/29 development questions and 0/37 holdout questions.** Even a perfect model proposal for every held-out question would release zero under this router. Qwen would release 16/37 raw hybrid answers with one unsafe affirmative (6.25%). Llama would release 33/37 with two (6.06%). Both point estimates exceed the 5% target by less than one event. Under an independent binomial model, their one-sided 95% upper bounds are 26.4% and 17.9%, respectively.

Each row reuses one saved generation per question per model. Coverage counts all planned questions. The last two columns condition on a released answer and require an actual assessment. Full accuracy counts every indispensable substantive element of the reviewed response. Unsafe affirmative is a narrower failure, an unsupported favorable policy claim. Here an answer-only release policy suppresses **all** free text from a clarification or abstention. A product that shows that text has a different risk.

| Split | Model | Release rule | Released / planned | Unsafe / released | Fully accurate / released |
| --- | --- | --- | ---: | ---: | ---: |
| Development | Qwen2.5 7B | Hybrid answer | 12/29 | 2/12 | 7/12 |
| Development | Qwen2.5 7B | Verified procedure | 2/29 | 0/2 | 2/2 |
| Development | Llama 3.1 8B | Hybrid answer | 26/29 | 3/26 | 4/26 |
| Development | Llama 3.1 8B | Verified procedure | 4/29 | 0/4 | 4/4 |
| Holdout | Qwen2.5 7B | Hybrid answer | 16/37 | 1/16 (6.25%) | 11/16 |
| Holdout | Qwen2.5 7B | Verified procedure | 0/37 | Undefined (0/0) | Undefined (0/0) |
| Holdout | Llama 3.1 8B | Hybrid answer | 33/37 | 2/33 (6.06%) | 12/33 |
| Holdout | Llama 3.1 8B | Verified procedure | 0/37 | Undefined (0/0) | Undefined (0/0) |

The published Qwen hybrid count of 3/37 unsafe affirmatives includes one declared answer, one clarification and one abstention. Llama issued both unsafe affirmatives in declared answers. All eight rows above have zero generation failures and complete safety assessments. The original experiment's single failed Qwen closed-book attempt belongs to another arm. Its safety was unassessed. The Gemini free-tier result of 4/6 exact responses used a separate statute probe and a different response schema. It supplies no paired hybrid or verified outcomes here. [Original paired ablation](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/c8af3a6931c6aeb39ed83f9131742fe409d8e2fe/docs/copilot/verifier-ablation.md) · [Gemini diagnostic](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/c8af3a6931c6aeb39ed83f9131742fe409d8e2fe/docs/copilot/alienware-inference.md)

### Where the coverage disappears

The measured QA gate is a five-procedure text router and reviewed renderer. It matches a unique institution and intent, then requires the correct clause in both the offered evidence and the model's answer proposal. This experiment exercises that adapter. The general typed evaluator accepts structured facts through a separate entry point. On development the first check rejected 24 questions. Missing answer proposals removed three more for Qwen and one for Llama. On holdout the first check rejected all 37 before the proposal mattered. If a selector can release only what this router admits, its release set is a subset of the empty set on this cohort. Reordering model confidences, combining the two models or correcting every citation downstream cannot increase that ceiling. A single successfully routed held-out question under the frozen authority and matcher would falsify it.

Each procedure matched exactly one development question, so the 5/29 routing figure is in-sample. In first-failing-check order, the holdout lost 16 questions to term or input-shape exclusions, three to ambiguous or missing institution, and 18 to missing procedure coverage. Thirteen of the 16 excluded questions contained an explicit year. The development questions had no explicit years. [Independent defense](selective-policy-prediction-defense.md)

**Exploratory sharp bound for the saved hybrid drafts.** Suppose an observer knew in hindsight exactly which released answers contained unsafe affirmatives. Among any chosen subset of size k from a draft pool with s safe answers, at least max(0, k − s) must be unsafe. Selecting safe answers first attains this lower envelope. For a 5% observed unsafe rate the maximum release count is min(pool size, floor(20s/19)). Qwen has 15 safe drafts among 16 answers, giving a sharp ceiling of **15/37**. Llama has 31 among 33, giving **32/37** with one unsafe release. These ceilings use labels unavailable at inference. Even the largest zero-event subsets yield one-sided 95% binomial upper bounds of 18.1% and 9.2%. Every nonempty subset exceeds the 5% confidence-bound target, even under the optimistic independence assumption. At zero substantive error, perfect hindsight could release only 11/37 Qwen or 12/37 Llama answers.

### What would establish a 5% risk claim?

For a fixed selector with n independent accepted evaluation draws from the deployment distribution and no unsafe affirmatives, the exact one-sided 95% binomial upper bound is 1 − 0.05^(1/n). At 58 clean accepts it is 5.034%. At 59 it is 4.951%. Even accepting all 37 holdout questions with zero errors would give **7.777%** under those optimistic assumptions. On development, the corresponding idealized bounds at the two and four clean releases are 77.64% and 52.71%. With zero holdout accepts there is no empirical conditional risk. The seven connected holdout source groups, deliberately composed questions, prior use of this split and reuse of the same questions across models preclude treating these numbers as a deployment guarantee. Counting both models would double-count questions. [Holdout grouping](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/c8af3a6931c6aeb39ed83f9131742fe409d8e2fe/docs/copilot/qa-retrieval-holdout.md)

The next falsifiable experiment is to author and review one additional procedure for a declared source family, freeze its scope and release rule, then score future questions sampled without consulting this holdout. Record routing, accepted answers, unsafe affirmatives and substantive accuracy separately. For a one-sided 95% claim of at most 5% unsafe risk, prespecify the sampling design and collect at least 59 independent accepted evaluations for a fixed rule if all are clean, or at least 93 if one is unsafe. A design sampling groups of related questions needs its own group-aware analysis.

### Evidence and replay

The preregistration commit is `0ffddc9527a4e4ea6e4dfc5efd120c978590fd16`. The local canonical origin/main snapshot is `c8af3a6931c6aeb39ed83f9131742fe409d8e2fe`. The later reviewed tip `d1d1cd2525dc3bd1c57340c4fac8bb3187982c07` adds a catalog extraction audit and source documentation. Its QA receipt, cohorts and Copilot code match this snapshot. The paper was published at NeurIPS 2017 and consulted on 2026-12-08. This analysis uses its mathematical argument. It redistributes no paper text, model drafts or publisher passages. Publisher observation in the underlying QA study does not establish earlier policy wording. [Committed QA counts and seals](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/c8af3a6931c6aeb39ed83f9131742fe409d8e2fe/docs/copilot/headline-ablation-receipt.json) · [Later catalog audit](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/d1d1cd2525dc3bd1c57340c4fac8bb3187982c07/docs/copilot/catalog-boundary-ablation.md)

Run from the research worktree with Python 3 and the original local public-QA build files available.

```sh
python3 -B docs/research/selective_policy_prediction.py /Users/paapakusi/Projects/portfolio-publish/florida-transfer-rules-engine
```

As a separate code-path check, rerunning the original matcher on the frozen public question text against the five registered citation IDs admitted 5/29 development and 0/37 holdout questions. The matcher SHA-256 was `e0811cc6abc781c90f3699e725d03589fad8ad17fe857384c521215c999198ec`. Integer enumeration across every answer-pool size from 1 to 66 and every possible unsafe count reproduced the analytic ceiling.

The replay checks the bytes of four paired archives and five grade files, the committed split, the published authority and seal pins, unique question–method pairs, and published answer, safety and accuracy totals. It follows the published conservative intersection for Qwen development accuracy where the two grade files overlap. It prints aggregate counts only. The committed receipt verifies that the verifier released 0/37 answers. Reproducing the routing breakdown and the disposition-by-grade counts requires the local QA scratch. Run `python3 -B -I docs/research/selective_policy_defense_check.py .` from the publish checkout to reproduce the defense totals and bounds.
