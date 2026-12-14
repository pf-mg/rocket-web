// Property 6: a tracked organization branding file fails the neutrality check.
// **Validates: Requirements 13.22, 13.23**
//
// For every generated list of tracked paths, the neutrality scan fails if and only if some
// path is inside an `org-branding/` folder and outside `docs/org-branding-sample/`.
// Only generated neutral data; the local org-branding/ folder of the repository is never read.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import fc from 'fast-check';
import { run, tracked_org_branding_violations } from '../../scripts/check-neutrality.mjs';

const DIRS = ['org-branding', 'org-branding-sample', 'docs', 'src', 'assets', 'a', 'b'];
const LEAVES = ['logo-light.svg', 'slide-1.png', 'manifest.json', 'readme.md', 'org-branding', 'x.txt'];

const pathArb = fc
	.tuple(fc.array(fc.constantFrom(...DIRS), { maxLength: 4 }), fc.constantFrom(...LEAVES))
	.map(([dirs, leaf]) => [...dirs, leaf].join('/'));
const pathsArb = fc.uniqueArray(pathArb, { maxLength: 8 });

// Independent oracle: some folder (not the file name) named exactly `org-branding`.
// The neutral sample lives in `org-branding-sample`, a different name, and never fails.
const isViolation = (p) => p.split('/').slice(0, -1).includes('org-branding');

test('tracked_org_branding_violations returns exactly the paths in org-branding/', () => {
	fc.assert(
		fc.property(pathsArb, (paths) => {
			assert.deepEqual(tracked_org_branding_violations(paths), paths.filter(isViolation));
		}),
		{ numRuns: 300 }
	);
});

test('the docs/org-branding-sample/ sample never fails', () => {
	fc.assert(
		fc.property(fc.constantFrom(...LEAVES), fc.constantFrom('logo-light.svg', 'slide-1.png'), (a, b) => {
			assert.deepEqual(
				tracked_org_branding_violations([`docs/org-branding-sample/${a}`, `docs/org-branding-sample/${b}`]),
				[]
			);
		}),
		{ numRuns: 50 }
	);
});

test('run() exits 1 if and only if a file is tracked in org-branding/ (temporary Git repository)', () => {
	const base = mkdtempSync(path.join(os.tmpdir(), 'orgbrand-prop-'));
	const termsFile = path.join(base, 'terms.txt'); // empty list, outside the temporary repository
	writeFileSync(termsFile, '# empty\n');
	const env = { NEUTRALITY_TERMS_FILE: termsFile };
	let counter = 0;
	try {
		fc.assert(
			fc.property(pathsArb, (paths) => {
				const repo = path.join(base, `repo-${counter++}`);
				mkdirSync(repo);
				const git = (...args) => execFileSync('git', args, { cwd: repo, stdio: 'ignore' });
				git('init', '-q');
				for (const p of paths) {
					const abs = path.join(repo, ...p.split('/'));
					try {
						mkdirSync(path.dirname(abs), { recursive: true });
						writeFileSync(abs, 'conteudo neutro\n');
					} catch {
						return; // generated file/folder collision: invalid for the file system
					}
				}
				if (paths.length > 0) git('add', '-A');
				const out = [];
				const code = run({ cwd: repo, env, reportDir: '.reports', allowlist: [] }, { out: (m) => out.push(m), err: () => {} });
				const expected = paths.some(isViolation) ? 1 : 0;
				assert.equal(code, expected);
				if (expected === 1) {
					assert.ok(out.some((l) => l.includes('rule=org-branding-tracked')));
				}
			}),
			{ numRuns: 15 }
		);
	} finally {
		rmSync(base, { recursive: true, force: true });
	}
});
