// Feature: language-theme-standardization, Property 7: theme and logo agree (Requirements 8.1 to 8.6).
// The new-chat placeholder is the real component in jsdom; its heavy children and the stores
// outside the theme are small stubs.
import { test, before, after, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import fc from 'fast-check';
import { LOGO_FOR_THEME, logoForTheme } from '../../src/lib/utils/theme.ts';
import { installDom, closeDom, loadComponent, settle } from './helpers/svelte-harness.mjs';

test('Property 7: the logo file is the one made for the theme, and the same theme gives the same file', () => {
	fc.assert(
		fc.property(fc.constantFrom('light', 'dark'), (theme) => {
			assert.equal(logoForTheme(theme), `/brand/rocket-logo-${theme}.svg`);
			assert.equal(logoForTheme(theme), logoForTheme(theme));
		}),
		{ numRuns: 200 }
	);
	assert.notEqual(LOGO_FOR_THEME.light, LOGO_FOR_THEME.dark);
});

test('both logo files are vector images served from the site itself', () => {
	for (const theme of ['light', 'dark']) {
		const url = logoForTheme(theme);
		assert.ok(url.startsWith('/') && !url.startsWith('//'), 'same-site path, not another site');
		const svg = fs.readFileSync(`static${url}`, 'utf8');
		assert.match(svg, /^<svg /);
		assert.ok(
			!/<image|<script|href="https?:/i.test(svg),
			'no raster, script or external reference'
		);
	}
});

installDom();
const media = { dark: false, listeners: new Set() };
globalThis.matchMedia = window.matchMedia = () => ({
	get matches() {
		return media.dark;
	},
	addEventListener: (_, fn) => media.listeners.add(fn),
	removeEventListener: (_, fn) => media.listeners.delete(fn)
});

let h;
let themeModule;
let stop = () => {};

before(async () => {
	const empty = '<div></div>';
	h = await loadComponent('src/lib/components/chat/Placeholder.svelte', {
		name: 'rocket-logo',
		stubs: {
			'#lib/i18n/context.ts': `import { readable } from 'svelte/store';
export const getI18n = () => readable({ t: (key) => key, language: 'en-US' });`,
			'svelte-sonner': 'export const toast = { error() {}, success() {} };',
			'#lib/utils/rocketRender.ts': `export const safeImageSrc = (src, fallback) => src || fallback;
export const renderMarkdownHtml = () => '';`,
			'#lib/stores/index.ts': `import { writable } from 'svelte/store';
export const config = writable({});
export const user = writable({ name: 'Ana' });
export const models = writable([]);
export const temporaryChatEnabled = writable(false);`,
			'#lib/utils/index.ts':
				'export const sanitizeResponseContent = (x) => x; export const extractCurlyBraceWords = () => [];',
			'#lib/constants.ts': "export const WEBUI_BASE_URL = '';",
			'./Suggestions.svelte': empty,
			'#lib/components/common/Tooltip.svelte': `<script>let { children } = $props();</script>{@render children?.()}`,
			'#lib/components/icons/EyeSlash.svelte': '<i></i>',
			'./MessageInput.svelte': empty
		}
	});
	themeModule = await h.importLocal('src/lib/utils/theme.ts');
});

after(() => {
	stop();
	h?.cleanup();
	closeDom();
});

beforeEach(() => {
	stop();
	document.body.innerHTML = '';
	localStorage.clear();
	media.dark = false;
	stop = themeModule.startThemeState();
});

const wait = () => settle(h.flushSync);
const render = async () => {
	const target = document.createElement('div');
	document.body.appendChild(target);
	h.mount(h.Component, {
		target,
		props: { createMessagePair() {}, stopResponse() {}, selectedModels: [], history: {} }
	});
	await wait();
	return target;
};

test('the home page shows the Rocket logo with the text alternative "Rocket"', async () => {
	const target = await render();
	const logo = target.querySelector('img[alt="Rocket"]');
	assert.ok(logo, 'logo image');
	assert.equal(logo.getAttribute('src'), '/brand/rocket-logo-light.svg');
	assert.ok(
		logo.compareDocumentPosition(target.querySelector('.text-3xl')) &
			window.Node.DOCUMENT_POSITION_FOLLOWING,
		'above the name'
	);
});

test('the logo follows the effective theme without a reload', async () => {
	const target = await render();
	const logo = () => target.querySelector('img[alt="Rocket"]').getAttribute('src');
	themeModule.selectTheme('dark');
	await wait();
	assert.equal(logo(), '/brand/rocket-logo-dark.svg');
	themeModule.selectTheme('light');
	await wait();
	assert.equal(logo(), '/brand/rocket-logo-light.svg');
	// A system change moves it while there is no override.
	media.dark = true;
	for (const fn of [...media.listeners]) fn({ matches: true });
	await wait();
	assert.equal(logo(), '/brand/rocket-logo-dark.svg');
});

test('an extra dark theme shows the logo made for dark backgrounds', async () => {
	const target = await render();
	themeModule.setThemeSetting('oled-dark');
	await wait();
	assert.equal(
		target.querySelector('img[alt="Rocket"]').getAttribute('src'),
		'/brand/rocket-logo-dark.svg'
	);
});

test('the component does not load the logo from another site', () => {
	const source = fs.readFileSync('src/lib/components/chat/Placeholder.svelte', 'utf8');
	assert.ok(!/src=\{?["']?https?:/.test(source));
});
