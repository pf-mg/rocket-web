// Feature: language-theme-standardization, Properties 2 to 5 (language and theme resolution).
// Runs src/lib/i18n/resolve.ts directly (Node strips the types). 200 iterations per property.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fc from 'fast-check';
import {
	SUPPORTED_LANGUAGES,
	FALLBACK_LANGUAGE,
	matchTag,
	systemLanguage,
	sanitizeStored,
	resolveLanguage,
	languageToStore,
	sanitizeTheme,
	resolveTheme,
	themeToStore
} from '../../src/lib/i18n/resolve.ts';

const RUNS = { numRuns: 200 };

// ---- generators -------------------------------------------------------------
const knownSubtag = fc.constantFrom('en', 'pt', 'es', 'zh', 'EN', 'Pt', 'ZH');
const otherSubtag = fc.constantFrom('ja', 'fr', 'de', 'ru', 'ca', 'vi', 'th', 'ko', 'ar', 'xx');
const region = fc.constantFrom(
	'US',
	'GB',
	'BR',
	'PT',
	'ES',
	'MX',
	'CN',
	'TW',
	'HK',
	'Hant',
	'Hans',
	'419'
);
const tag = fc.oneof(
	knownSubtag,
	otherSubtag,
	fc.tuple(fc.oneof(knownSubtag, otherSubtag), region).map(([s, r]) => `${s}-${r}`),
	fc.constantFrom(
		'',
		'-',
		'*',
		'e',
		'english',
		'en--US',
		'-en',
		' en',
		'en US',
		'123',
		'\u4e2d\u6587'
	),
	fc.string({ maxLength: 12 })
);
const systemList = fc.array(tag, { maxLength: 8 });
const stored = fc.oneof(
	fc.constant(null),
	fc.constant(undefined),
	fc.constantFrom(...SUPPORTED_LANGUAGES),
	fc.constantFrom('ja', 'ja-JP', 'en-GB', 'pt-br', 'en', 'zh-TW', 'system', '', 'null'),
	fc.string({ maxLength: 10 })
);
const supported = fc.constantFrom(...SUPPORTED_LANGUAGES);
const theme = fc.constantFrom('light', 'dark');

// ---- reference model (written apart from the implementation) ------------------
const referenceMatch = (t) => {
	if (!/^[A-Za-z]{2,3}([-_][A-Za-z0-9]{1,8})*$/.test(t)) return null;
	return (
		{ en: 'en-US', pt: 'pt-BR', es: 'es-ES', zh: 'zh-CN' }[t.split(/[-_]/)[0].toLowerCase()] ?? null
	);
};

test('Property 2: language resolution', () => {
	fc.assert(
		fc.property(systemList, stored, (list, value) => {
			const result = resolveLanguage(list, value);
			assert.ok(SUPPORTED_LANGUAGES.includes(result), 'always one of the four');
			if (SUPPORTED_LANGUAGES.includes(value)) return assert.equal(result, value);
			const first = list.map(referenceMatch).find((m) => m !== null);
			assert.equal(result, first ?? 'en-US');
			// A stored value outside the four is ignored.
			assert.equal(result, systemLanguage(list));
			assert.equal(sanitizeStored(value), null);
		}),
		RUNS
	);
});

test('Property 2: region variants and the fallback follow the subtag', () => {
	for (const [input, expected] of [
		['pt-PT', 'pt-BR'],
		['en-GB', 'en-US'],
		['es-MX', 'es-ES'],
		['zh-TW', 'zh-CN'],
		['zh-Hant', 'zh-CN'],
		['ja-JP', null]
	]) {
		assert.equal(matchTag(input), expected, input);
	}
	assert.equal(systemLanguage([]), FALLBACK_LANGUAGE);
	assert.equal(FALLBACK_LANGUAGE, 'en-US');
	assert.equal(systemLanguage(['ja', 'fr-CA', 'es-AR', 'pt']), 'es-ES');
});

test('Property 3: a language selection stores only a difference', () => {
	fc.assert(
		fc.property(supported, systemList, (selected, list) => {
			const toStore = languageToStore(selected, list);
			if (selected === systemLanguage(list)) assert.equal(toStore, null);
			else assert.equal(toStore, selected);
			// After the store step the tool resolves to the selection.
			assert.equal(resolveLanguage(list, toStore), selected);
		}),
		RUNS
	);
});

test('Property 4: theme resolution', () => {
	fc.assert(
		fc.property(
			theme,
			fc.oneof(
				fc.constantFrom(
					'light',
					'dark',
					'system',
					'oled-dark',
					'rose-pine',
					'her',
					'',
					null,
					undefined
				),
				fc.string({ maxLength: 8 })
			),
			(system, value) => {
				const result = resolveTheme(system, value);
				if (value === 'light' || value === 'dark') assert.equal(result, value);
				else {
					assert.equal(result, system);
					assert.equal(sanitizeTheme(value), null);
				}
			}
		),
		RUNS
	);
});

test('Property 5: a theme selection stores only a difference', () => {
	fc.assert(
		fc.property(theme, theme, (selected, system) => {
			const toStore = themeToStore(selected, system);
			assert.equal(toStore, selected === system ? null : selected);
			assert.equal(resolveTheme(system, toStore), selected);
		}),
		RUNS
	);
});
