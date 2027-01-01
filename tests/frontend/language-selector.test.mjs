// Language_Selector and Language_Badge: contents, flags as images, keyboard, screen reader names,
// and consistency with the settings dialog (Requirements 4.2 to 4.8). Mounts the real components
// in jsdom; only the i18n context is replaced by a small fake that returns each key.
import { test, before, after, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import i18next from 'i18next';
import { installDom, closeDom, loadComponent, settle } from './helpers/svelte-harness.mjs';

installDom();

let h;
let language;
let index;

before(async () => {
	// The real i18next instance, started empty: only the language switching is under test.
	await i18next.init({ lng: 'en-US', fallbackLng: 'en-US', resources: {} });
	h = await loadComponent('src/lib/components/common/LanguageSelector.svelte', {
		name: 'language-selector',
		stubs: {
			'#lib/i18n/context.ts': `import { readable } from 'svelte/store';
export const getI18n = () => readable({ t: (key) => key });`
		}
	});
	language = await h.importLocal('src/lib/i18n/language.ts');
	index = await h.importLocal('src/lib/i18n/index.ts');
});

after(() => {
	h?.cleanup();
	closeDom();
});

const NAMES = ['English', 'Português (Brasil)', 'Español', '中文 (简体)'];
const $ = (selector) => document.body.querySelector(selector);
const $$ = (selector) => [...document.body.querySelectorAll(selector)];
const wait = () => settle(h.flushSync);

const render = async (props = {}) => {
	const target = document.createElement('div');
	document.body.appendChild(target);
	const app = h.mount(h.Component, { target, props });
	await wait();
	return app;
};
const key = async (element, name) => {
	element.dispatchEvent(
		new window.KeyboardEvent('keydown', { key: name, bubbles: true, cancelable: true })
	);
	await wait();
};
const click = async (element) => {
	element.dispatchEvent(new window.MouseEvent('click', { bubbles: true }));
	await wait();
};

beforeEach(() => {
	document.body.innerHTML = '';
	localStorage.clear();
	Object.defineProperty(window.navigator, 'languages', { value: ['en-US'], configurable: true });
	index.changeLanguage('en-US');
});

test('closed: shows the badge of the effective language as an image plus a text code', async () => {
	index.changeLanguage('pt-BR');
	await render();
	const button = $('button');
	const img = button.querySelector('img');
	assert.equal(img.getAttribute('src'), '/flags/br.svg');
	assert.equal(img.getAttribute('alt'), '', 'the code and the name carry the meaning');
	assert.equal(button.textContent.trim(), 'PT-BR');
	assert.equal($('[role="listbox"]'), null);
});

test('open: one badge and one native name for each of the four languages, no emoji', async () => {
	await render();
	await click($('button'));
	const options = $$('[role="option"]');
	assert.equal(options.length, 4);
	assert.deepEqual(
		options.map((o) => o.querySelector('span[lang]').textContent),
		NAMES
	);
	assert.deepEqual(
		options.map((o) => o.querySelector('img').getAttribute('src')),
		['/flags/us.svg', '/flags/br.svg', '/flags/es.svg', '/flags/cn.svg']
	);
	assert.deepEqual(
		options.map((o) => o.querySelector('[data-language-badge] > span').textContent),
		['EN-US', 'PT-BR', 'ES-ES', 'ZH-CN']
	);
	assert.ok(!/\p{Regional_Indicator}/u.test(document.body.innerHTML), 'no flag emoji');
	for (const option of options) assert.equal(option.querySelector('img').getAttribute('alt'), '');
});

test('the flag files exist and are plain SVG', () => {
	for (const file of ['us', 'br', 'es', 'cn']) {
		const svg = fs.readFileSync(`static/flags/${file}.svg`, 'utf8');
		assert.match(svg, /^<svg [^>]*viewBox="0 0 36 24"/);
		assert.ok(
			!/<image|href=|<script/i.test(svg),
			`${file}.svg has no embedded or external content`
		);
	}
});

test('screen reader names: button names the current language, listbox and options are labelled', async () => {
	index.changeLanguage('es-ES');
	await render();
	const button = $('button');
	assert.equal(button.getAttribute('aria-label'), 'Language: Español');
	assert.equal(button.getAttribute('aria-haspopup'), 'listbox');
	assert.equal(button.getAttribute('aria-expanded'), 'false');
	await click(button);
	assert.equal(button.getAttribute('aria-expanded'), 'true');
	const listbox = $('[role="listbox"]');
	assert.equal(listbox.getAttribute('aria-label'), 'Language');
	assert.equal(button.getAttribute('aria-controls'), listbox.id);
	const selected = $$('[role="option"]').filter((o) => o.getAttribute('aria-selected') === 'true');
	assert.equal(selected.length, 1);
	assert.match(selected[0].textContent, /Español/);
	assert.equal(listbox.getAttribute('aria-activedescendant'), selected[0].id);
});

test('keyboard: arrows, Home, End, Enter, Escape', async () => {
	await render();
	const button = $('button');
	button.focus();
	await key(button, 'ArrowDown');
	const listbox = $('[role="listbox"]');
	assert.ok(listbox, 'ArrowDown opens the list');
	assert.equal(document.activeElement, listbox, 'focus moves into the list');
	const active = () =>
		$$('[role="option"]').findIndex((o) => o.id === listbox.getAttribute('aria-activedescendant'));
	assert.equal(active(), 0);
	await key(listbox, 'ArrowDown');
	assert.equal(active(), 1);
	await key(listbox, 'End');
	assert.equal(active(), 3);
	await key(listbox, 'ArrowDown');
	assert.equal(active(), 3, 'stops at the last option');
	await key(listbox, 'Home');
	assert.equal(active(), 0);
	await key(listbox, 'Escape');
	assert.equal($('[role="listbox"]'), null, 'Escape closes');
	assert.equal(document.activeElement, button, 'focus returns to the button');

	await key(button, 'ArrowDown');
	await key($('[role="listbox"]'), 'End');
	await key($('[role="listbox"]'), 'Enter');
	assert.equal($('[role="listbox"]'), null);
	assert.equal(button.textContent.trim(), 'ZH-CN', 'Enter selects and the badge follows');
	assert.equal(localStorage.getItem('locale'), 'zh-CN');
	assert.equal(document.documentElement.getAttribute('lang'), 'zh-CN');
});

test('selecting stores only a difference from the system language', async () => {
	await render();
	await click($('button'));
	await click($$('[role="option"]')[1]); // pt-BR differs from the system (en-US)
	assert.equal(localStorage.getItem('locale'), 'pt-BR');
	await click($('button'));
	await click($$('[role="option"]')[0]); // en-US equals the system language
	assert.equal(localStorage.getItem('locale'), null, 'the stored override is deleted');
	assert.equal(language.LANGUAGE_OPTIONS.length, 4);
});

test('consistency: selector and settings row share one store and one change function', async () => {
	await render();
	index.changeLanguage('es-ES', true); // what the settings row does
	await wait();
	assert.equal($('button').textContent.trim(), 'ES-ES');
	assert.equal(localStorage.getItem('locale'), 'es-ES');
	const settings = fs.readFileSync('src/lib/components/chat/Settings/General.svelte', 'utf8');
	assert.match(settings, /effectiveLanguage/);
	assert.match(settings, /changeLanguage\(lang, true\)/);
});

test('both navbars mount the selector on the right side, before the user menu', () => {
	for (const file of [
		'src/lib/components/layout/Navbar.svelte',
		'src/lib/components/chat/Navbar.svelte'
	]) {
		const source = fs.readFileSync(file, 'utf8');
		const selector = source.indexOf('<LanguageSelector');
		assert.ok(selector > 0, `${file} mounts LanguageSelector`);
		assert.ok(selector > source.indexOf('id="new-chat-button"'), 'on the right group');
		assert.ok(selector < source.indexOf('<UserMenu'), 'before the user menu');
	}
});
