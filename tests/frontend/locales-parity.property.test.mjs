// Feature: language-theme-standardization, Property 1: locale parity.
// Also fails when a locale directory outside the four exists (Requirement 9.3).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import fc from 'fast-check';

const LOCALES_DIR = path.resolve('src/lib/i18n/locales');
const FOUR = ['en-US', 'pt-BR', 'es-ES', 'zh-CN'];

const load = (lang) =>
	JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, lang, 'translation.json'), 'utf8'));
const locales = Object.fromEntries(FOUR.map((lang) => [lang, load(lang)]));
const english = locales['en-US'];
const englishKeys = Object.keys(english);

// An empty value means "show the key" in this i18n setup, so the key is the text.
const textOf = (table, key) => (table[key] === '' ? key : table[key]);
const placeholders = (text) =>
	[...text.matchAll(/\{\{\s*[^}\s]+\s*\}\}/g)].map((m) => m[0].replace(/\s/g, '')).sort();

test('only the four supported locale directories exist', () => {
	const dirs = fs
		.readdirSync(LOCALES_DIR, { withFileTypes: true })
		.filter((entry) => entry.isDirectory())
		.map((entry) => entry.name)
		.sort();
	assert.deepEqual(dirs, [...FOUR].sort());
});

test('languages.json lists exactly the four languages', () => {
	const list = JSON.parse(fs.readFileSync(path.join(LOCALES_DIR, 'languages.json'), 'utf8'));
	assert.deepEqual(
		list.map((item) => item.code),
		FOUR
	);
	assert.deepEqual(
		list.map((item) => item.title),
		['English', 'Português (Brasil)', 'Español', '中文 (简体)']
	);
});

test('Property 1: every language has the key set of en-US', () => {
	for (const lang of FOUR) {
		const keys = Object.keys(locales[lang]);
		assert.deepEqual(
			englishKeys.filter((k) => !(k in locales[lang])),
			[],
			`${lang} lacks keys`
		);
		assert.deepEqual(
			keys.filter((k) => !(k in english)),
			[],
			`${lang} has extra keys`
		);
	}
});

test('Property 1: placeholders and plural forms match en-US for any key', () => {
	fc.assert(
		fc.property(fc.constantFrom(...englishKeys), fc.constantFrom(...FOUR), (key, lang) => {
			const reference = placeholders(textOf(english, key));
			assert.deepEqual(placeholders(textOf(locales[lang], key)), reference, `${lang}: ${key}`);
		}),
		{ numRuns: 200 }
	);
	// Plural forms are separate keys (`key_one`, `key_other`); the key-set test above covers them.
	// Walking every key once makes the check exhaustive and not only sampled.
	for (const lang of FOUR) {
		for (const key of englishKeys) {
			assert.deepEqual(
				placeholders(textOf(locales[lang], key)),
				placeholders(textOf(english, key)),
				`${lang}: ${key}`
			);
		}
	}
});
