import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const productPaths = new Set(["showcase/app.js", "showcase/explorer/explorer.js", "showcase/shared.js"]);
const report = JSON.parse(readFileSync(process.argv[2], "utf8"));
assert.equal(report?.metric, "Chrome V8 precise source-range union", "Unexpected coverage metric");
assert.ok(Array.isArray(report.runs), "Coverage must list its runs");
assert.ok(Array.isArray(report.scripts), "Coverage must list its scripts");

const sampled = new Set();
for (const run of report.runs) {
  assert.ok(run && productPaths.has(run.sourcePath), "Unexpected coverage run path");
  assert.ok(typeof run.configuration === "string" && run.configuration.trim(), "Missing run configuration");
  assert.ok(typeof run.entryState === "string" && run.entryState.trim(), "Missing run entry state");
  sampled.add(run.sourcePath);
}

const covered = new Set();
for (const script of report.scripts) {
  assert.ok(script && productPaths.has(script.sourcePath), "Unexpected coverage script path");
  const { sourcePath, executedRanges, totalRanges, ranges } = script;
  assert.ok(!covered.has(sourcePath), `Duplicate script: ${sourcePath}`);
  assert.ok(Array.isArray(ranges), `Missing range list: ${sourcePath}`);
  const offsets = new Set();
  let executed = 0;
  for (const range of ranges) {
    assert.ok(range, `Missing range: ${sourcePath}`);
    const { startOffset, endOffset } = range;
    assert.ok(Number.isSafeInteger(startOffset) && startOffset >= 0 &&
      Number.isSafeInteger(endOffset) && endOffset > startOffset &&
      typeof range.executed === "boolean", `Invalid range: ${sourcePath}`);
    const key = `${startOffset}:${endOffset}`;
    assert.ok(!offsets.has(key), `Duplicate range: ${sourcePath} ${key}`);
    offsets.add(key);
    if (range.executed) executed += 1;
  }
  assert.equal(totalRanges, ranges.length, `Total range count mismatch: ${sourcePath}`);
  assert.equal(executedRanges, executed, `Executed range count mismatch: ${sourcePath}`);
  assert.ok(executed > 0, `No executed ranges: ${sourcePath}`);
  covered.add(sourcePath);
  console.log(`${sourcePath}: ${executedRanges}/${totalRanges} V8 source ranges executed`);
}

for (const path of productPaths) {
  assert.ok(sampled.has(path) && covered.has(path), `Missing product coverage: ${path}`);
}
