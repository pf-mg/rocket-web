import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');

test('vite.config.ts forces runes for project files and not for node_modules', () => {
const source = readFileSync(path.join(root, 'vite.config.ts'), 'utf8');
assert.ok(!/runes:\s*false/.test(source), 'legacy mode must not be forced');
assert.ok(!existsSync(path.join(root, 'svelte.config.js')), 'svelte.config.js is not used by SvelteKit 3');
const match = source.match(/dynamicCompileOptions\(\{ filename \}\) \{([\s\S]*?)\n\s*\},/);
assert.ok(match, 'dynamicCompileOptions must be declared in vite.config.ts');
const dynamic = new Function('{ filename }', match[1]);
assert.deepEqual(dynamic({ filename: path.join(root, 'src', 'lib', 'A.svelte') }), { runes: true });
assert.equal(dynamic({ filename: path.join(root, 'node_modules', 'lib', 'B.svelte') }), undefined);
});
test('component inventory reports zero Legacy_Syntax', () => {
const result = spawnSync(process.execPath, ['scripts/svelte-inventory.mjs', '--check'], {
cwd: root,
encoding: 'utf8'
});
assert.equal(result.status, 0, result.stdout + result.stderr);
});
