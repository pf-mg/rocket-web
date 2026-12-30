// Theme_Switch and the pre-paint theme script (Requirements 6.1 and 6.3 to 6.11).
// The switch is the real component in jsdom. The script of src/app.html runs against a fake
// document, before any component code exists.
import { test, before, after, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import { installDom, closeDom, loadComponent, settle } from './helpers/svelte-harness.mjs';
import { themePlan, themeSide, DARK_THEMES, LIGHT_THEMES } from '../../src/lib/utils/theme.ts';

installDom();

// A controllable prefers-color-scheme.
const media = { dark: false, listeners: new Set() };
const matchMedia = () => ({
	get matches() {
		return media.dark;
	},
	addEventListener: (_, fn) => media.listeners.add(fn),
	removeEventListener: (_, fn) => media.listeners.delete(fn)
});
window.matchMedia = matchMedia;
globalThis.matchMedia = matchMedia;
const setSystemDark = (dark) => {
	media.dark = dark;
	for (const fn of [...media.listeners]) fn({ matches: dark });
};

let h;
let themeModule;
let stop = () => {};

before(async () => {
	h = await loadComponent('src/lib/components/common/ThemeSwitch.svelte', {
		name: 'theme-switch',
		stubs: {
			'#lib/i18n/context.ts': `import { readable } from 'svelte/store';
export const getI18n = () => readable({ t: (key) => key });`
		}
	});
	themeModule = await h.importLocal('src/lib/utils/theme.ts');
});

after(() => {
	h?.cleanup();
	closeDom();
});

const wait = () => settle(h.flushSync);
const $ = (selector) => document.body.querySelector(selector);
const render = async () => {
	const target = document.createElement('div');
	document.body.appendChild(target);
	h.mount(h.Component, { target });
	await wait();
};
const click = async (element) => {
	element.dispatchEvent(new window.MouseEvent('click', { bubbles: true }));
	await wait();
};
const start = () => {
	stop();
	stop = themeModule.startThemeState();
};

beforeEach(() => {
	stop();
	stop = () => {};
	document.body.innerHTML = '';
	document.documentElement.className = '';
	document.head.innerHTML = '<meta name="theme-color" content="#171717">';
	localStorage.clear();
	setSystemDark(false);
	media.listeners.clear();
});

test('renders an on/off switch with an accessible name, a sun and a moon', async () => {
	start();
	await render();
	const button = $('button[role="switch"]');
	assert.ok(button, 'role switch');
	assert.equal(button.tagName, 'BUTTON', 'a real button: Enter and Space work natively');
	assert.equal(button.getAttribute('type'), 'button');
	assert.equal(button.getAttribute('aria-label'), 'Dark mode');
	assert.equal(button.getAttribute('aria-checked'), 'false');
	assert.equal(button.querySelectorAll('svg').length, 2, 'sun and moon');
	for (const svg of button.querySelectorAll('svg'))
		assert.equal(svg.getAttribute('aria-hidden'), 'true');
});

test('moving the switch stores only a difference from the system theme', async () => {
	start();
	await render();
	const button = $('button[role="switch"]');
	await click(button); // light (system) -> dark: differs, stored
	assert.equal(localStorage.getItem('theme'), 'dark');
	assert.equal(button.getAttribute('aria-checked'), 'true');
	assert.ok(document.documentElement.classList.contains('dark'));
	assert.ok(!document.documentElement.classList.contains('light'));
	assert.equal(
		document.querySelector('meta[name="theme-color"]').getAttribute('content'),
		'#171717'
	);
	await click(button); // back to the system theme: the key is deleted
	assert.equal(localStorage.getItem('theme'), null);
	assert.equal(button.getAttribute('aria-checked'), 'false');
	assert.ok(document.documentElement.classList.contains('light'));
});

test('without an override the page follows a system change, with no reload', async () => {
	start();
	await render();
	const button = $('button[role="switch"]');
	setSystemDark(true);
	await wait();
	assert.equal(button.getAttribute('aria-checked'), 'true');
	assert.ok(document.documentElement.classList.contains('dark'));
	setSystemDark(false);
	await wait();
	assert.equal(button.getAttribute('aria-checked'), 'false');
	assert.ok(document.documentElement.classList.contains('light'));
});

test('with an override a system change does not move the switch', async () => {
	localStorage.setItem('theme', 'light');
	setSystemDark(false);
	start();
	await render();
	const button = $('button[role="switch"]');
	setSystemDark(true);
	await wait();
	assert.equal(button.getAttribute('aria-checked'), 'false');
	assert.equal(localStorage.getItem('theme'), 'light');
});

test('a stored `system` value means no override', async () => {
	localStorage.setItem('theme', 'system');
	setSystemDark(true);
	start();
	await render();
	assert.equal($('button[role="switch"]').getAttribute('aria-checked'), 'true');
});

test('extra themes: dark side for oled-dark, her and rose-pine; light side for rose-pine-dawn', async () => {
	assert.deepEqual([...DARK_THEMES, ...LIGHT_THEMES].map(themeSide), [
		...DARK_THEMES.map(() => 'dark'),
		...LIGHT_THEMES.map(() => 'light')
	]);
	start();
	await render();
	const button = $('button[role="switch"]');
	for (const extra of ['oled-dark', 'her', 'rose-pine']) {
		themeModule.setThemeSetting(extra);
		await wait();
		assert.equal(button.getAttribute('aria-checked'), 'true', extra);
	}
	themeModule.setThemeSetting('rose-pine-dawn');
	await wait();
	assert.equal(button.getAttribute('aria-checked'), 'false');

	// Moving the switch from an extra dark theme selects plain light (the system is dark here).
	setSystemDark(true);
	themeModule.setThemeSetting('oled-dark');
	await wait();
	await click(button);
	assert.equal(localStorage.getItem('theme'), 'light');
	assert.equal(button.getAttribute('aria-checked'), 'false');
	// And from an extra light theme it selects plain dark, which equals the system: key deleted.
	themeModule.setThemeSetting('rose-pine-dawn');
	await wait();
	await click(button);
	assert.equal(localStorage.getItem('theme'), null);
	assert.equal(button.getAttribute('aria-checked'), 'true');
});

test('both navbars mount the switch to the left of the language selector', () => {
	for (const file of [
		'src/lib/components/layout/Navbar.svelte',
		'src/lib/components/chat/Navbar.svelte'
	]) {
		const source = fs.readFileSync(file, 'utf8');
		const markup = source.slice(source.indexOf('id="new-chat-button"'));
		const theme = markup.indexOf('<ThemeSwitch');
		const language = markup.indexOf('<LanguageSelector');
		assert.ok(theme > 0 && language > theme, `${file}: ThemeSwitch before LanguageSelector`);
		assert.ok(language < markup.indexOf('<UserMenu'), 'both before the user menu');
	}
});

// ---- the inline script of app.html -------------------------------------------------------

const html = fs.readFileSync('src/app.html', 'utf8');
const scriptSource = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
	.map((m) => m[1])
	.find((code) => code.includes('prefers-color-scheme'));

const runScript = ({ stored, systemDark, storage = 'ok', hasMatchMedia = true }) => {
	const classes = new Set();
	const props = {};
	let meta = '#171717';
	let writes = 0;
	const listeners = [];
	const mediaQuery = { matches: systemDark, addEventListener: (_, fn) => listeners.push(fn) };
	const window = { onload: null };
	if (hasMatchMedia) window.matchMedia = () => mediaQuery;
	const document = {
		documentElement: {
			classList: {
				add: (name) => classes.add(name),
				remove: (name) => classes.delete(name),
				contains: (name) => classes.has(name)
			},
			style: { setProperty: (name, value) => (props[name] = value) }
		},
		querySelector: () => ({ setAttribute: (_, value) => (meta = value), getAttribute: () => meta }),
		getElementById: () => null
	};
	const localStorage = {
		getItem: () => {
			if (storage === 'blocked') throw new Error('blocked');
			return stored ?? null;
		},
		setItem: () => writes++,
		removeItem: () => writes++
	};
	// No component code exists in this context: the classes must be set by the script alone.
	vm.runInNewContext(`(function(){${scriptSource}})()`, {
		window,
		document,
		localStorage,
		Image: class {}
	});
	return { classes, props, meta: () => meta, writes: () => writes, window, listeners, mediaQuery };
};

test('pre-paint script: found in app.html and runs without any component code', () => {
	assert.ok(scriptSource, 'inline theme script exists');
	const { classes } = runScript({ stored: 'dark', systemDark: false });
	assert.deepEqual([...classes], ['dark']);
});

test('pre-paint script gives the same result as the resolver for every setting and system theme', () => {
	const settings = [
		null,
		'system',
		'light',
		'dark',
		'oled-dark',
		'her',
		'rose-pine',
		'rose-pine dark',
		'rose-pine-dawn',
		'rose-pine-dawn light',
		'',
		'junk'
	];
	for (const stored of settings) {
		for (const systemDark of [false, true]) {
			const plan = themePlan(stored, systemDark ? 'dark' : 'light');
			const run = runScript({ stored, systemDark });
			const label = `${stored} / system ${systemDark ? 'dark' : 'light'}`;
			assert.deepEqual([...run.classes].sort(), [...plan.classes].sort(), label);
			assert.equal(run.meta(), plan.metaColor, label);
			assert.equal(run.writes(), 0, `${label}: the script never writes the stored theme`);
			if (stored === 'oled-dark') assert.equal(run.props['--color-gray-900'], '#000000');
		}
	}
});

test('pre-paint script: no stored theme follows the system, a stored one wins', () => {
	assert.deepEqual([...runScript({ stored: null, systemDark: true }).classes], ['dark']);
	assert.deepEqual([...runScript({ stored: null, systemDark: false }).classes], ['light']);
	assert.deepEqual([...runScript({ stored: 'light', systemDark: true }).classes], ['light']);
	assert.deepEqual([...runScript({ stored: 'dark', systemDark: false }).classes], ['dark']);
	assert.deepEqual([...runScript({ stored: 'system', systemDark: true }).classes], ['dark']);
});

test('pre-paint script: blocked storage and missing matchMedia fall back to light', () => {
	assert.deepEqual([...runScript({ storage: 'blocked', systemDark: true }).classes], ['dark']);
	assert.deepEqual([...runScript({ stored: 'dark', hasMatchMedia: false }).classes], ['dark']);
	assert.deepEqual([...runScript({ stored: null, hasMatchMedia: false }).classes], ['light']);
});

test('pre-paint script follows a system change only while there is no override', () => {
	const noOverride = runScript({ stored: null, systemDark: false });
	noOverride.mediaQuery.matches = true;
	noOverride.listeners.forEach((fn) => fn());
	assert.deepEqual([...noOverride.classes], ['dark']);

	const override = runScript({ stored: 'light', systemDark: false });
	override.mediaQuery.matches = true;
	override.listeners.forEach((fn) => fn());
	assert.deepEqual([...override.classes], ['light']);
	assert.equal(typeof override.window.applyTheme, 'function', 'window.applyTheme is defined');
});
