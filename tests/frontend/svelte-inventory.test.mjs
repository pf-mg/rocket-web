// Unit tests of the component inventory (scripts/svelte-inventory.mjs).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

import { analyzeFile, strip, LEGACY_KEYS } from '../../scripts/svelte-inventory.mjs';

const FIXTURES = join(dirname(fileURLToPath(import.meta.url)), '..', 'fixtures', 'svelte');
const THIRD_PARTY = ['svelte-sonner', 'bits-ui'];

function analyze(name) {
	const text = readFileSync(join(FIXTURES, name), 'utf8');
	return analyzeFile(`tests/fixtures/svelte/${name}`, text, THIRD_PARTY);
}

test('legacy component: counts each kind of legacy syntax and stays pending', () => {
	const r = analyze('Legacy.svelte');
	assert.equal(r.state, 'pending');
	assert.deepEqual(r.counts, {
		exportLet: 2,
		exportLetModule: 1,
		reactive: 1,
		onDirective: 2,
		slot: 1,
		slotAttr: 1,
		createEventDispatcher: 2,
		beforeUpdate: 2,
		afterUpdate: 2,
		newComponent: 1,
		props$$: 1,
		restProps$$: 1,
		slots$$: 1
	});
	assert.equal(r.legacy_total, LEGACY_KEYS.reduce((t, k) => t + r.counts[k], 0));
	assert.deepEqual(r.third_party, ['svelte-sonner']);
});

test('runes component: zero legacy syntax and state migrated', () => {
	const r = analyze('Runes.svelte');
	assert.equal(r.state, 'migrated');
	assert.equal(r.legacy_total, 0);
	assert.ok(r.runes >= 4);
	assert.deepEqual(r.third_party, []);
});

test('mixed component: runes with remaining legacy syntax stays pending', () => {
	const r = analyze('Mixed.svelte');
	assert.equal(r.state, 'pending');
	assert.equal(r.counts.exportLet, 1);
	assert.equal(r.counts.slot, 1);
	assert.equal(r.counts.onDirective, 0);
	assert.equal(r.legacy_total, 2);
	assert.ok(r.runes > 0);
	assert.deepEqual(r.third_party, ['svelte-sonner']);
});

test('file without runes or legacy syntax is "no legacy syntax"', () => {
	const r = analyzeFile('src/x.svelte', '<script>\n\tconst a = 1;\n</script>\n<p>{a}</p>\n', THIRD_PARTY);
	assert.equal(r.state, 'no legacy syntax');
	assert.equal(r.legacy_total, 0);
});

test('.ts file: counts createEventDispatcher and finds the third-party library', () => {
	const r = analyzeFile(
		'src/lib/x.ts',
		"import { createEventDispatcher } from 'svelte';\nimport { x } from 'bits-ui/internal';\n",
		THIRD_PARTY
	);
	assert.equal(r.counts.createEventDispatcher, 1);
	assert.deepEqual(r.third_party, ['bits-ui']);
	assert.equal(r.state, 'pending');
});

test('strip removes comments and keeps the line count', () => {
	const src = "a // x\n/* b\nc */ 'd'\n";
	const out = strip(src, { strings: false });
	assert.equal(out.split('\n').length, src.split('\n').length);
	assert.ok(!out.includes('x') && !out.includes('b') && !out.includes('d'));
	assert.ok(strip(src, { strings: true }).includes("'d'"));
});
