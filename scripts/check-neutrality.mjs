import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, statSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

// Neutrality scanner. Finds configured terms (literal, case- and
// accent-insensitive) and generic patterns (private IPv4, government/academic
// domains, e-mail addresses) in tracked and untracked, non-ignored files.
// Output is always redacted: path, line, term id and rule, never the match.
//
// Matching semantics mirror the pleiades scanner (scripts/scan-neutrality.py)
// so the shared ~/.neutrality/terms.txt behaves the same in both repositories.

export const TERMS_ENV_VAR = "NEUTRALITY_TERMS_FILE";
export const DEFAULT_REPORT_DIR = ".neutrality-reports";

const repoRoot = fileURLToPath(new URL("../", import.meta.url));
const allowlistPath = path.join(repoRoot, "scripts/neutrality-allowlist.json");

export const GENERIC_RULES = ["gov-domain", "email"];

// Casefold, then NFKD and drop combining marks. Repeats until stable so the
// result is idempotent for exotic characters.
export function normalize(text) {
  let current = text;
  for (let index = 0; index < 4; index += 1) {
    const folded = current.toLowerCase().replace(/ß/g, "ss").replace(/ς/g, "σ");
    const next = folded.normalize("NFKD").replace(/\p{Mn}/gu, "");
    if (next === current) {
      break;
    }
    current = next;
  }
  return current;
}

// NEUTRALITY_TERMS_FILE, else ~/.neutrality/terms.txt when it exists, else null.
export function resolveTermsFilePath(envValue, _repoRoot = repoRoot, home = os.homedir()) {
  if (envValue) {
    return path.resolve(envValue);
  }
  const fallback = path.join(home, ".neutrality", "terms.txt");
  return existsSync(fallback) ? fallback : null;
}

// Literal terms, one per line. Blank lines and lines starting with "#" are
// ignored. Duplicates after normalization collapse into one term.
export function loadTermsFile(filePath) {
  const content = readFileSync(filePath, "utf8");
  const seen = new Set();
  const terms = [];
  for (const raw of content.split(/\r\n|\r|\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) {
      continue;
    }
    const normalized = normalize(line);
    if (normalized && !seen.has(normalized)) {
      seen.add(normalized);
      terms.push({ id: terms.length + 1, normalized });
    }
  }
  return terms;
}

function isInside(candidate, dir) {
  const relative = path.relative(dir, candidate);
  return relative === "" || (!relative.startsWith("..") && !path.isAbsolute(relative));
}

// Throws when the terms file lives inside the repository and is not ignored by
// Git. `isIgnored(absolutePath)` tells whether Git ignores the file.
export function assertTermsFileOutsideRepo(termsPath, root = repoRoot, isIgnored = () => false) {
  const absolute = path.resolve(termsPath);
  if (isInside(absolute, path.resolve(root)) && !isIgnored(absolute)) {
    throw new Error("Terms_File must be kept outside Git: it is inside the repository and not ignored.");
  }
}

const privateIpPattern =
  /(?<![\d.])(?:10(?:\.\d{1,3}){3}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}|192\.168(?:\.\d{1,3}){2})(?!\d)/g;
const govDomainPattern =
  /(?<![A-Za-z0-9-])(?:[A-Za-z0-9-]+\.)+(?:gov(?:\.[A-Za-z]{2})?|(?:mil|jus|leg|edu)\.br)(?![A-Za-z0-9-])/i;
// Domain part: first label must contain a letter and the last label (TLD) must be
// alphabetic, so package specs such as name@1.2.3 or name@1.0.0-rc.alpha don't match.
const emailPattern =
  /[A-Za-z0-9._%+-]+@([A-Za-z0-9-]*[A-Za-z][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![A-Za-z0-9-])/g;
// Reserved names (RFC 2606 / RFC 6761) used for placeholders; they point to nobody.
const reservedEmailDomain = /(?:^|\.)(?:example\.(?:com|net|org)|example|test|invalid|localhost)$/i;

// Long base64 or hex runs (integrity hashes, data URIs, keys) carry no words, but a
// short term can appear inside them by chance. They are blanked before term matching.
const blobPattern = /[A-Za-z0-9+/=_-]{40,}/g;
export function stripBlobs(line) {
  return line.replace(blobPattern, (run) => {
    const base64Like = /[a-z]/.test(run) && /[A-Z]/.test(run) && /\d/.test(run);
    const hexLike = /^[0-9a-fA-F]+$/.test(run);
    return base64Like || hexLike ? " " : run;
  });
}

function validOctets(text) {
  return text.split(".").every((part) => Number(part) <= 255);
}

// True when the line holds a private-network IPv4 address (10/8, 172.16/12, 192.168/16).
export function hasPrivateIp(line) {
  for (const match of line.matchAll(privateIpPattern)) {
    if (validOctets(match[0])) {
      return true;
    }
  }
  return false;
}

// Labels of the generic patterns present in a line.
export function genericChecks(line) {
  const labels = [];
  if (govDomainPattern.test(line)) {
    labels.push("gov-domain");
  }
  for (const match of line.matchAll(emailPattern)) {
    if (!reservedEmailDomain.test(match[1])) {
      labels.push("email");
      break;
    }
  }
  return labels;
}

// True for NUL bytes or invalid UTF-8.
export function isBinary(buffer) {
  if (buffer.includes(0)) {
    return true;
  }
  try {
    new TextDecoder("utf-8", { fatal: true }).decode(buffer);
    return false;
  } catch {
    return true;
  }
}

// Secret rules. Findings use source "secret", which the allowlist never removes.
// The PEM header pattern is built so this file does not match itself.
export const PRIVATE_KEY_RULE = "secret:private-key";
export const CERT_FILE_RULE = "secret:cert-file";
export const PRIVATE_IP_RULE = "secret:private-ip";
export const LOCAL_PATTERN_RULE = "secret:local-pattern";
export const LOCAL_PATTERNS_FILE = ".scan-local.txt";
const privateKeyPattern = /-{5}BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-{5}/;
const certFileExtensions = [".key", ".pem", ".crt", ".cer", ".p12", ".pfx", ".csr"];

// Finding for a certificate or key file, by extension.
export function scanCertFile(relPath) {
  const lower = String(relPath).replace(/\\/g, "/").toLowerCase();
  return certFileExtensions.some((ext) => lower.endsWith(ext))
    ? [{ path: relPath, source: "secret", rule: CERT_FILE_RULE }]
    : [];
}

// Institution-specific patterns from the untracked `.scan-local.txt` at the repo
// root: one regex or literal per line, "#" for comments, case-insensitive. A line
// that is not a valid regex is matched as a literal. Missing file: no patterns.
export function loadLocalPatterns(root = repoRoot) {
  const file = path.join(root, LOCAL_PATTERNS_FILE);
  if (!existsSync(file)) {
    return [];
  }
  const patterns = [];
  for (const raw of readFileSync(file, "utf8").split(/\r\n|\r|\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) {
      continue;
    }
    try {
      patterns.push(new RegExp(line, "i"));
    } catch {
      patterns.push(new RegExp(line.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "i"));
    }
  }
  return patterns;
}

// Findings for one file's text: secrets, term matches and generic patterns per line.
export function scanFile(filePath, content, terms, generic = true, localPatterns = []) {
  const findings = [];
  const lines = content.split(/\r\n|\r|\n/);
  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    if (privateKeyPattern.test(line)) {
      findings.push({ path: filePath, line: index + 1, source: "secret", rule: PRIVATE_KEY_RULE });
    }
    if (hasPrivateIp(line)) {
      findings.push({ path: filePath, line: index + 1, source: "secret", rule: PRIVATE_IP_RULE });
    }
    if (localPatterns.some((pattern) => pattern.test(line))) {
      findings.push({ path: filePath, line: index + 1, source: "secret", rule: LOCAL_PATTERN_RULE });
    }
    if (terms.length > 0) {
      const normalized = normalize(stripBlobs(line));
      for (const term of terms) {
        if (normalized.includes(term.normalized)) {
          findings.push({ path: filePath, line: index + 1, source: "content", rule: `term:${term.id}` });
        }
      }
    }
    if (generic) {
      for (const label of genericChecks(line)) {
        findings.push({ path: filePath, line: index + 1, source: "generic", rule: `generic:${label}` });
      }
    }
  }
  return findings;
}

// Findings for a file path or name (no line number).
export function scanPath(relPath, terms) {
  const normalized = normalize(relPath);
  return terms
    .filter((term) => normalized.includes(term.normalized))
    .map((term) => ({ path: relPath, source: "path", rule: `term:${term.id}` }));
}

// Removes generic findings and secret:private-ip findings listed in the
// allowlist. Term findings, private keys, certificate files and local patterns
// are never removed, whatever the allowlist says.
export function applyAllowlist(findings, allowlist) {
  const entries = Array.isArray(allowlist) ? allowlist : (allowlist?.entries ?? []);
  const allowed = new Set(entries.map((entry) => `${entry.path}\u0000${entry.rule}`));
  return findings.filter((finding) => {
    if (finding.source !== "generic" && finding.rule !== PRIVATE_IP_RULE) {
      return true;
    }
    return !allowed.has(`${finding.path}\u0000${finding.rule}`);
  });
}

export function formatRedacted(finding) {
  const where = finding.line == null ? finding.path : `${finding.path}:${finding.line}`;
  if (finding.rule.startsWith("term:")) {
    return `${where} termId=${finding.rule.slice(5)} rule=term`;
  }
  return `${where} rule=${finding.rule}`;
}

// Tracked paths located in an `org-branding/` directory (any depth). The
// neutral sample lives in `docs/org-branding-sample/`, a different directory
// name, so it is never matched.
export function tracked_org_branding_violations(paths) {
  return paths.filter((p) => {
    const segments = String(p).replace(/\\/g, "/").split("/").slice(0, -1);
    return segments.some((segment) => segment.toLowerCase() === "org-branding");
  });
}

export function listTrackedFiles(cwd = repoRoot) {
  const output = git(["ls-files", "-z"], cwd).toString("utf8");
  return output.split("\u0000").filter(Boolean);
}

function git(args, cwd) {
  return execFileSync("git", args, { cwd, encoding: "buffer", maxBuffer: 256 * 1024 * 1024 });
}

// Tracked files plus untracked files that Git does not ignore.
export function listScannableFiles(cwd = repoRoot) {
  const output = git(["ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd).toString("utf8");
  return [...new Set(output.split("\u0000").filter(Boolean))];
}

function isGitIgnored(absolutePath, cwd) {
  try {
    git(["check-ignore", "-q", "--", absolutePath], cwd);
    return true;
  } catch {
    return false;
  }
}

function loadAllowlist() {
  if (!existsSync(allowlistPath)) {
    return [];
  }
  return JSON.parse(readFileSync(allowlistPath, "utf8"));
}

function parseArgs(argv) {
  const options = { reportDir: DEFAULT_REPORT_DIR, summary: false };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === "--report-dir") {
      options.reportDir = argv[++index];
    } else if (arg === "--summary") {
      options.summary = true;
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }
  return options;
}

// Returns the exit code. `io` lets callers capture output.
export function run(options = {}, io = { out: console.log, err: console.error }) {
  const cwd = options.cwd ?? repoRoot;
  const env = options.env ?? process.env;
  const reportDir = options.reportDir ?? DEFAULT_REPORT_DIR;

  let terms = [];
  const termsPath = resolveTermsFilePath(env[TERMS_ENV_VAR], cwd);
  if (termsPath) {
    try {
      assertTermsFileOutsideRepo(termsPath, cwd, (candidate) => isGitIgnored(candidate, cwd));
      terms = loadTermsFile(termsPath);
    } catch (error) {
      const message = error instanceof Error && error.message.startsWith("Terms_File must")
        ? error.message
        : `Cannot read Terms_File at ${termsPath}.`;
      io.err(`check-neutrality: ${message}`);
      return 1;
    }
  } else {
    io.err("check-neutrality: WARNING: no Terms_File configured; running Generic_Checks only (partial result).");
  }

  const orgViolations = tracked_org_branding_violations(listTrackedFiles(cwd));
  for (const violation of orgViolations) {
    io.out(`${violation} rule=org-branding-tracked`);
  }
  if (orgViolations.length > 0) {
    io.err(`check-neutrality: ${orgViolations.length} tracked file(s) inside an org-branding directory.`);
    return 1;
  }
  const reportRoot = path.resolve(cwd, reportDir);
  const allowlist = options.allowlist ?? loadAllowlist();
  const localPatterns = options.localPatterns ?? loadLocalPatterns(cwd);
  let findings = [];
  let scanned = 0;
  let binarySkipped = 0;

  for (const relPath of listScannableFiles(cwd)) {
    const absolute = path.resolve(cwd, relPath);
    if (isInside(absolute, reportRoot)) {
      continue;
    }
    findings.push(...scanPath(relPath, terms));
    findings.push(...scanCertFile(relPath));

    let buffer;
    try {
      if (!statSync(absolute).isFile()) {
        continue;
      }
      buffer = readFileSync(absolute);
    } catch {
      continue; // deleted in the working tree, or unreadable
    }
    if (isBinary(buffer)) {
      binarySkipped += 1;
      continue;
    }
    scanned += 1;
    findings.push(...scanFile(relPath, buffer.toString("utf8"), terms, true, localPatterns));
  }

  findings = applyAllowlist(findings, allowlist);

  for (const finding of findings) {
    io.out(formatRedacted(finding));
  }

  if (options.summary) {
    const counts = new Map();
    for (const finding of findings) {
      const label = finding.source === "path"
        ? "path-term"
        : finding.rule.startsWith("term:")
          ? "term"
          : finding.source === "secret"
            ? finding.rule
            : finding.rule.slice(8);
      counts.set(label, (counts.get(label) ?? 0) + 1);
    }
    for (const [label, count] of [...counts].sort()) {
      io.out(`summary ${label}=${count}`);
    }
  }

  if (findings.length > 0) {
    io.err(`check-neutrality: ${findings.length} finding(s) in ${new Set(findings.map((f) => f.path)).size} file(s).`);
    return 1;
  }
  io.out(`check-neutrality: OK. Scanned ${scanned} file(s), skipped ${binarySkipped} binary file(s).${termsPath ? "" : " Partial result (no Terms_File)."}`);
  return 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  try {
    process.exitCode = run({ ...parseArgs(process.argv.slice(2)), cwd: process.cwd() });
  } catch (error) {
    console.error(`check-neutrality: ${error instanceof Error ? error.message : String(error)}`);
    process.exitCode = 1;
  }
}
