import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";

import {
  LOCAL_PATTERN_RULE,
  PRIVATE_IP_RULE,
  loadLocalPatterns,
  scanFile,
} from "../../scripts/check-neutrality.mjs";

// Addresses are built from pieces so this file never matches the scanner itself.
const priv = (a, b, c, d) => [a, b, c, d].join(".");
const rules = (text, local = []) => scanFile("x.txt", text, [], true, local).map((f) => f.rule);

test("private-network addresses are reported as secret:private-ip", () => {
  assert.equal(PRIVATE_IP_RULE, "secret:private-ip");
  for (const ip of [priv(10, 0, 0, 1), priv(10, 255, 255, 255), priv(172, 16, 0, 1), priv(172, 31, 9, 9), priv(192, 168, 1, 5)]) {
    assert.deepEqual(rules(`host ${ip} here`), [PRIVATE_IP_RULE], ip);
  }
});

test("public, out-of-range and reserved example addresses are not reported", () => {
  for (const ip of [priv(172, 15, 0, 1), priv(172, 32, 0, 1), priv(11, 0, 0, 1), priv(192, 0, 2, 10), priv(198, 51, 100, 7), priv(203, 0, 113, 9), priv(10, 300, 1, 1)]) {
    assert.deepEqual(rules(`host ${ip}`), [], ip);
  }
});

test("local patterns come from .scan-local.txt only when it exists", () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), "scan-local-"));
  try {
    assert.deepEqual(loadLocalPatterns(dir), []);
    writeFileSync(path.join(dir, ".scan-local.txt"), "# comment\n\nfoo\\.bar\\.example\n[unclosed\n");
    const patterns = loadLocalPatterns(dir);
    assert.equal(patterns.length, 2);
    assert.deepEqual(rules("see FOO.bar.example", patterns), [LOCAL_PATTERN_RULE]);
    assert.deepEqual(rules("a [unclosed literal", patterns), [LOCAL_PATTERN_RULE]);
    assert.deepEqual(rules("# comment", patterns), []);
    assert.deepEqual(rules("nothing", patterns), []);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});