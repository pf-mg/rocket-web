import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');

test('svelte.config.js forces runes for project files and not for node_modules', async () => {
const source = readFileSync(path.join(root, 'svelte.config.js'), 'utf8');
assert.ok(!/runes:\s*false/.test(source), 'legacy mode must not be forced');
const { default: config } = await import(new URL('file:///' + path.join(root, 'svelte.config.js').replace(/\\/g, '/')));
const dynamic = config.vitePlugin?.dynamicCompileOptions;
assert.equal(typeof dynamic, 'function');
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
