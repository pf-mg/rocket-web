// Task 7.2 (rocket-web-hardening): browser AI packages and Pyodide must not be
// present in the dependency tree. Requirement 2.13.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const PACKAGES = ['kokoro-js', '@huggingface/transformers', 'sharp', 'pyodide'];

// Collect every package name found anywhere in an `npm ls --json --all` tree.
function collect(deps, found = new Set()) {
	for (const [name, info] of Object.entries(deps ?? {})) {
		found.add(name);
		collect(info?.dependencies, found);
	}
	return found;
}

test('npm ls finds none of kokoro-js, @huggingface/transformers, sharp, pyodide', () => {
	// `npm ls` exits 1 when nothing matches in some versions, so only stdout is trusted.
	const r = spawnSync('npm', ['ls', '--json', '--all', ...PACKAGES], {
		cwd: root,
		encoding: 'utf8',
		shell: true
	});
	const tree = JSON.parse(r.stdout || '{}');
	const found = collect(tree.dependencies);
	for (const name of PACKAGES) {
		assert.ok(!found.has(name), `${name} is still in the dependency tree`);
	}
	assert.deepEqual([...found].filter((n) => PACKAGES.includes(n)), []);
});
