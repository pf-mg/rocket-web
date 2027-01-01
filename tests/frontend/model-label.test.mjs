// Feature: language-theme-standardization, Property 6: the Auto label (Requirements 7.1 to 7.7).
// Also scans the Svelte files: one that prints a model name without modelLabel fails the test.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import fc from 'fast-check';
import { modelLabel, AUTO_LABEL } from '../../src/lib/utils/modelLabel.ts';

const RUNS = { numRuns: 200 };

test('Property 6: Auto if and only if the identifier is exactly `auto`', () => {
	const id = fc.oneof(
		fc.constant('auto'),
		fc.constantFrom('Auto', 'AUTO', 'auto ', ' auto', 'auto-1', 'my-auto-tuner', 'automatic', ''),
		fc.string({ maxLength: 12 })
	);
	const name = fc.oneof(
		fc.constant(undefined),
		fc.constant('auto'),
		fc.constant('Auto'),
		fc.string({ maxLength: 12 })
	);
	fc.assert(
		fc.property(id, name, (modelId, modelName) => {
			const model = { id: modelId, name: modelName };
			const before = { ...model };
			const label = modelLabel(model);
			if (modelId === 'auto') assert.equal(label, 'Auto');
			else
				assert.equal(
					label,
					modelName ?? modelId,
					'the name is unchanged (or the id when there is no name)'
				);
			assert.deepEqual(model, before, 'the identifier and the name are never changed');
		}),
		RUNS
	);
});

test('examples: a model that merely contains `auto` keeps its name; a name-only answer works through the id', () => {
	assert.equal(modelLabel({ id: 'auto', name: 'auto' }), 'Auto');
	assert.equal(modelLabel({ id: 'auto' }), 'Auto');
	assert.equal(modelLabel({ id: 'm1', name: 'my-auto-tuner' }), 'my-auto-tuner');
	assert.equal(modelLabel({ id: 'm2', name: 'Autopilot' }), 'Autopilot');
	assert.equal(modelLabel({ id: 'gpt-x' }), 'gpt-x');
	// A server answer that only has a name spelled `auto`: the caller passes it as the identifier.
	assert.equal(modelLabel({ id: 'auto' }), AUTO_LABEL);
	assert.equal(modelLabel(null), '');
	assert.equal(modelLabel(undefined), '');
});

// ---- scan --------------------------------------------------------------------------------

// Files that read model.name as data (an API payload, a name field of a form), never as text for
// a person to read. Each entry says why.
const ALLOW = new Map([
	['src/lib/components/chat/Chat.svelte', 'modelName is metadata sent to the backend'],
	['src/lib/components/chat/Messages/RateComment.svelte', 'the model name is feedback payload data']
]);

const walk = (dir) =>
	fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
		const full = path.join(dir, entry.name);
		return entry.isDirectory() ? walk(full) : full.endsWith('.svelte') ? [full] : [];
	});

// A model value followed by .name (or .info.name) in markup: model.name, models[i]?.name,
// $models.find(...)?.name, data?.model?.name, item.model?.name ...
const MODEL_NAME =
	/(?:\b[\w$]*[mM]odels?\w*(?:\[[^\]]*\])?(?:\.find\((?:[^()]|\([^()]*\))*\))?[?!]?\.(?:info[?]?\.)?name\b|\bm[?]?\.name\b)/;

/** Printed occurrences: mustache tags `{...}` (one line) that read a model name without modelLabel. */
export const findUnlabelled = (source) => {
	const hits = [];
	source.split(/\r?\n/).forEach((line, index) => {
		for (const tag of line.matchAll(/\{([^{}]*)\}/g)) {
			const inner = tag[1];
			if (line[tag.index - 1] === '$') continue; // a template literal in script, not markup
			if (/^\s*[#:@/]/.test(inner)) continue; // block tags are conditions, not output
			if (inner.includes('modelLabel(')) continue;
			if (!MODEL_NAME.test(inner)) continue;
			if (/\bname\s*:/.test(inner)) continue; // an object literal field
			hits.push({ line: index + 1, text: line.trim() });
		}
	});
	return hits;
};

test('scan: no Svelte file prints a model name without modelLabel', () => {
	const offenders = [];
	for (const file of walk('src')) {
		const rel = file.split(path.sep).join('/');
		if (ALLOW.has(rel)) continue;
		for (const hit of findUnlabelled(fs.readFileSync(file, 'utf8')))
			offenders.push(`${rel}:${hit.line}: ${hit.text}`);
	}
	assert.deepEqual(
		offenders,
		[],
		'print model names through modelLabel() from #lib/utils/modelLabel.ts'
	);
});

test('scan: the detector catches an unlabelled print and accepts the helper', () => {
	assert.equal(findUnlabelled('<div>{model.name}</div>').length, 1);
	assert.equal(findUnlabelled('<div>{$models.find((x) => x.id === id)?.name}</div>').length, 1);
	assert.equal(findUnlabelled('<img alt={model?.name ?? model.id} />').length, 1);
	assert.equal(findUnlabelled('<div>{modelLabel(model)}</div>').length, 0);
	assert.equal(findUnlabelled('{#if models[i]?.name}').length, 0);
	assert.equal(findUnlabelled('<div>{group.name}</div>').length, 0);
	assert.equal(findUnlabelled('const x = { name: model.name };').length, 0);
});

test('scan: every allow-list entry still exists', () => {
	for (const file of ALLOW.keys()) assert.ok(fs.existsSync(file), file);
});

// ---- the four languages show "Auto" ----------------------------------------------------------

test('the four languages show "Auto": the label is a constant, not a translation key', () => {
	const helper = fs.readFileSync('src/lib/utils/modelLabel.ts', 'utf8');
	assert.ok(!/i18n|\.t\(/.test(helper.replace(/\/\/.*$/gm, '')), 'the helper does not translate');
	// The settings option "Auto" (src/lib/components/chat/Settings/Interface.svelte) is a different
	// word with its own key and may differ by language; it never names the Auto model.
	for (const lang of ['en-US', 'pt-BR', 'es-ES', 'zh-CN']) {
		JSON.parse(
			fs.readFileSync(path.join('src/lib/i18n/locales', lang, 'translation.json'), 'utf8')
		);
		assert.equal(modelLabel({ id: 'auto', name: 'auto' }), 'Auto', lang);
	}
});
