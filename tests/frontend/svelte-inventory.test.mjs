// Testes unitários do inventário de componentes (scripts/svelte-inventory.mjs).
// Requisitos 3.1 e 3.4.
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

test('componente legado: conta cada tipo de Legacy_Syntax e fica pendente', () => {
	const r = analyze('Legacy.svelte');
	assert.equal(r.state, 'pendente');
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

test('componente com runes: zero Legacy_Syntax e estado migrado', () => {
	const r = analyze('Runes.svelte');
	assert.equal(r.state, 'migrado');
	assert.equal(r.legacy_total, 0);
	assert.ok(r.runes >= 4);
	assert.deepEqual(r.third_party, []);
});

test('componente misto: runes com sintaxe legada restante continua pendente', () => {
	const r = analyze('Mixed.svelte');
	assert.equal(r.state, 'pendente');
	assert.equal(r.counts.exportLet, 1);
	assert.equal(r.counts.slot, 1);
	assert.equal(r.counts.onDirective, 0);
	assert.equal(r.legacy_total, 2);
	assert.ok(r.runes > 0);
	assert.deepEqual(r.third_party, ['svelte-sonner']);
});

test('arquivo sem runes e sem sintaxe legada fica "sem sintaxe legada"', () => {
	const r = analyzeFile('src/x.svelte', '<script>\n\tconst a = 1;\n</script>\n<p>{a}</p>\n', THIRD_PARTY);
	assert.equal(r.state, 'sem sintaxe legada');
	assert.equal(r.legacy_total, 0);
});

test('arquivo .ts: conta createEventDispatcher e identifica biblioteca de terceiros', () => {
	const r = analyzeFile(
		'src/lib/x.ts',
		"import { createEventDispatcher } from 'svelte';\nimport { x } from 'bits-ui/internal';\n",
		THIRD_PARTY
	);
	assert.equal(r.counts.createEventDispatcher, 1);
	assert.deepEqual(r.third_party, ['bits-ui']);
	assert.equal(r.state, 'pendente');
});

test('strip remove comentários e preserva o número de linhas', () => {
	const src = "a // x\n/* b\nc */ 'd'\n";
	const out = strip(src, { strings: false });
	assert.equal(out.split('\n').length, src.split('\n').length);
	assert.ok(!out.includes('x') && !out.includes('b') && !out.includes('d'));
	assert.ok(strip(src, { strings: true }).includes("'d'"));
});
