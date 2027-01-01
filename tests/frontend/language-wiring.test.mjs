// Wiring of the language rules: start sequence, storage key, `lang` attribute, formats
// (Requirements 2.5, 2.6, 3.4, 3.5, 3.6). Runs the real i18n modules in jsdom.
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import i18next from 'i18next';
import { installDom } from './helpers/svelte-harness.mjs';

installDom();
const setSystem = (...list) =>
	Object.defineProperty(window.navigator, 'languages', { value: list, configurable: true });

const language = await import('../../src/lib/i18n/language.ts');
const index = await import('../../src/lib/i18n/index.ts');
await i18next.init({ lng: 'en-US', fallbackLng: 'en-US', resources: {} });

beforeEach(() => {
	localStorage.clear();
	setSystem('en-US');
	document.documentElement.setAttribute('lang', 'en-US');
});

test('the stored choice uses the existing key `locale` and wins over the system', () => {
	assert.equal(language.LANGUAGE_STORAGE_KEY, 'locale');
	setSystem('es-MX');
	assert.equal(language.startLanguage(), 'es-ES');
	localStorage.setItem('locale', 'zh-CN');
	assert.equal(language.startLanguage(), 'zh-CN');
});

test('start: an empty system list gives en-US and a removed language is deleted', () => {
	setSystem();
	Object.defineProperty(window.navigator, 'language', { value: '', configurable: true });
	assert.equal(language.startLanguage(), 'en-US');
	setSystem('pt-PT', 'en-US');
	localStorage.setItem('locale', 'ja');
	assert.equal(language.startLanguage(), 'pt-BR');
	assert.equal(localStorage.getItem('locale'), null, 'the stale value is removed');
});

test('start: unreadable storage counts as no override', () => {
	const real = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
	Object.defineProperty(globalThis, 'localStorage', {
		configurable: true,
		get() {
			throw new Error('blocked');
		}
	});
	try {
		setSystem('zh-TW');
		assert.equal(language.startLanguage(), 'zh-CN');
		assert.doesNotThrow(() => language.persistLanguageSelection('pt-BR'));
	} finally {
		Object.defineProperty(globalThis, 'localStorage', real);
	}
});

test('initI18n sets the document lang to the effective language', () => {
	setSystem('es-ES');
	index.initI18n();
	assert.equal(document.documentElement.getAttribute('lang'), 'es-ES');
	assert.equal(i18next.language, 'es-ES');
	assert.equal(localStorage.getItem('locale'), null, 'the detected language is never stored');
});

test('changeLanguage shows the language at once and stores only a difference', () => {
	index.changeLanguage('pt-BR');
	assert.equal(document.documentElement.getAttribute('lang'), 'pt-BR');
	assert.equal(localStorage.getItem('locale'), null, 'no persist, no write');
	index.changeLanguage('pt-BR', true);
	assert.equal(localStorage.getItem('locale'), 'pt-BR');
	assert.equal(i18next.language, 'pt-BR');
	index.changeLanguage('en-US', true); // equals the system language
	assert.equal(localStorage.getItem('locale'), null);
	assert.equal(document.documentElement.getAttribute('lang'), 'en-US');
});

test('changeLanguage maps a value outside the four to en-US', () => {
	index.changeLanguage('ja', true);
	assert.equal(document.documentElement.getAttribute('lang'), 'en-US');
	assert.equal(localStorage.getItem('locale'), null);
});

test('formats follow the effective language', () => {
	const date = new Date(Date.UTC(2026, 2, 5, 12, 0, 0));
	index.changeLanguage('en-US');
	const english = date.toLocaleString(language.formatLocale(), { month: 'long', timeZone: 'UTC' });
	index.changeLanguage('pt-BR');
	assert.equal(language.formatLocale(), 'pt-BR');
	const portuguese = date.toLocaleString(language.formatLocale(), {
		month: 'long',
		timeZone: 'UTC'
	});
	assert.equal(english, 'March');
	assert.equal(portuguese, 'março');
	index.changeLanguage('zh-CN');
	assert.equal((1234567.5).toLocaleString(language.formatLocale()), '1,234,567.5');
	index.changeLanguage('es-ES');
	assert.equal((1234.5).toLocaleString(language.formatLocale()), '1234,5');
});

test('code that prints dates uses the effective language, not the browser default', () => {
	for (const file of [
		'src/lib/utils/index.ts',
		'src/lib/components/chat/Settings/Account/APIKeySection.svelte'
	]) {
		const source = fs.readFileSync(file, 'utf8');
		assert.ok(!/toLocaleString\(\s*\)/.test(source), `${file}: toLocaleString() with no locale`);
		assert.ok(!/toLocaleString\('default'/.test(source), `${file}: 'default' locale`);
	}
	const html = fs.readFileSync('src/app.html', 'utf8');
	assert.match(html, /<html lang="en-US">/);
});
