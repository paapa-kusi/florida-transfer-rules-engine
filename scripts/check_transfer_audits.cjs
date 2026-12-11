const { performance } = require("node:perf_hooks");
const fs = require("node:fs");
const path = require("node:path");
const stage = process.argv[2] || path.join(__dirname, "..");
const deck = require("../data/transfer/student-audit-questions.json");

for (const script of ["audit-data.js", "audit-engine.js"]) {
  require(path.resolve(stage, "showcase/copilot", script));
}

const { transferAuditData, transferAudit } = globalThis;

function grade({ query, answer, reference }) {
  const { rows } = transferAudit.audit(transferAuditData, query);
  const expectedTarget = answer.kind === "partial_bundle" ? "ACG2021" : answer.target;
  const candidate = rows.find((row) => row.kind === answer.kind && row.target === expectedTarget);
  const correct = candidate && (!answer.catalog_hours ||
    [candidate.hours?.source, candidate.hours?.target, candidate.hours?.difference].join() === answer.catalog_hours.join());
  const precise = candidate?.evidence.some(({ source_url, source_record }) =>
    source_url === reference.source_url && (reference.source_record == null || source_record === reference.source_record));
  return { correct: Boolean(correct && (answer.kind === "no_evidence" || precise)),
    wrongVersion: answer.kind === "no_evidence" && rows.some(({ kind }) => kind === "equivalent") };
}

const elapsed = [];
const counts = { covered: [0, 0], unsupported: [0, 0], wrong_version_affirmatives: [0, 0] };
const failures = [];
for (const item of deck.cases) {
  const tick = performance.now();
  const result = grade(item);
  elapsed.push(performance.now() - tick);
  const count = counts[item.answer.kind === "no_evidence" ? "unsupported" : "covered"];
  count[1]++;
  count[0] += Number(result.correct);
  counts.wrong_version_affirmatives[0] += Number(result.wrongVersion);
  counts.wrong_version_affirmatives[1]++;
  if (!result.correct) failures.push(item.id);
}

elapsed.sort((a, b) => a - b);
const percentile = (q) => Number(elapsed[Math.ceil(elapsed.length * q) - 1].toFixed(3));
const receipt = { ...counts, engine_ms: { p50: percentile(0.50), p95: percentile(0.95) }, failures };
const text = JSON.stringify(receipt, null, 2) + "\n";
if (process.env.AUDIT_RECEIPT) fs.writeFileSync(process.env.AUDIT_RECEIPT, text);
process.stdout.write(text);
process.exitCode = deck.cases.length < 100 || failures.length || counts.wrong_version_affirmatives[0] ? 1 : 0;
