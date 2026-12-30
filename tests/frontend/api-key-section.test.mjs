// Account > API Key: the full key appears only right after creation and leaves the page state
// when the dialog closes (Requirements 7.7, 7.8, 8.10). Compiles the real component with the
// Svelte compiler and mounts it in jsdom; only its imports are replaced by small stubs.
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { compile } from 'svelte/compiler';
import { JSDOM } from 'jsdom';

const dom = new JSDOM('<!doctype html><html><body></body></html>', { pretendToBeVisual: true, url: 'http://localhost/' });
// Expose the jsdom window and its DOM interfaces (Node, Text, Comment, ...) as globals.
for (const name of Object.getOwnPropertyNames(dom.window)) {
if (/^[A-Z]/.test(name) && !(name in globalThis)) {
Object.defineProperty(globalThis, name, { value: dom.window[name], configurable: true, writable: true });
}
}
for (const name of ['window', 'document', 'localStorage']) {
Object.defineProperty(globalThis, name, { value: dom.window[name], configurable: true, writable: true });
}
globalThis.requestAnimationFrame = dom.window.requestAnimationFrame.bind(dom.window);
globalThis.localStorage.token = 'test-token';

const FULL_KEY = 'sk-0123456789abcdef0123456789abcdef';
const info = (extra = {}) => ({
	api_key_hint: 'sk-…cdef',
	created_at: 1_700_000_000,
	expires_at: null,
	last_used_at: null,
	...extra
});

// Fakes of the HTTP layer, set per test.
const api = { get: async () => null, create: async () => ({ api_key: FULL_KEY, ...info() }), remove: async () => true };
const calls = { create: 0, remove: 0, copied: [] };
globalThis.__apiKeyTest = { api, calls };

const root = path.resolve('.');
const workDir = path.resolve('node_modules/.cache/api-key-section', `${process.pid}.${Date.now()}`);
const clientIndex = pathToFileURL(path.resolve('node_modules/svelte/src/index-client.js')).href;

const stubs = {
	'#lib/i18n/context.ts': `import { readable } from 'svelte/store';
export const getI18n = () => readable({ t: (key) => key });`,
	'#lib/i18n/language.ts': `import { readable } from 'svelte/store';
export const effectiveLanguage = readable('en-US');`,
	'svelte-sonner': `export const toast = { success() {}, error() {} };`,
	'#lib/apis/auths/index.ts': `const t = () => globalThis.__apiKeyTest;
export const getAPIKey = () => t().api.get();
export const createAPIKey = () => { t().calls.create++; return t().api.create(); };
export const deleteAPIKey = () => { t().calls.remove++; return t().api.remove(); };`,
	'#lib/utils/index.ts': `export const copyToClipboard = (text) => { globalThis.__apiKeyTest.calls.copied.push(text); };`
};
const svelteStubs = {
	'#lib/components/icons/Plus.svelte': `<i></i>`,
	'#lib/components/common/Modal.svelte': `<script>
	let { show = $bindable(false), children } = $props();
</script>
{#if show}<div data-testid="modal">{@render children?.()}</div>{/if}`,
	'#lib/components/common/ConfirmDialog.svelte': `<script>
	let { show = $bindable(false), title = '', message = '', confirmLabel = '', onConfirm = () => {} } = $props();
</script>
{#if show}
	<div data-testid="confirm-dialog"><b>{title}</b><p>{message}</p>
		<button data-testid="confirm-yes" onclick={async () => { show = false; await onConfirm(); }}>{confirmLabel}</button>
		<button data-testid="confirm-no" onclick={() => { show = false; }}>cancel</button>
	</div>
{/if}`
};

const compileSvelte = (source, filename, fileFor) => {
	const { js } = compile(source, { generate: 'client', runes: true, filename, dev: false });
	return js.code
		.replace(/from '([^']+)'/g, (match, spec) => {
			if (spec === 'svelte') return `from '${clientIndex}'`;
			const target = fileFor(spec);
			return target ? `from '${pathToFileURL(target).href}'` : match;
		});
};

let mount, unmount, flushSync, Component;

before(async () => {
	fs.mkdirSync(workDir, { recursive: true });
	const files = new Map();
	let n = 0;
	for (const [spec, code] of Object.entries(stubs)) {
		const file = path.join(workDir, `stub${n++}.mjs`);
		fs.writeFileSync(file, code.replace(/from '([^']+)'/g, (m, s) => (s === 'svelte' ? `from '${clientIndex}'` : m)));
		files.set(spec, file);
	}
	for (const [spec, code] of Object.entries(svelteStubs)) {
		const file = path.join(workDir, `stub${n++}.mjs`);
		fs.writeFileSync(file, compileSvelte(code, `${spec}`, (s) => files.get(s)));
		files.set(spec, file);
	}
	const componentPath = path.join(root, 'src/lib/components/chat/Settings/Account/APIKeySection.svelte');
	const out = path.join(workDir, 'APIKeySection.mjs');
	fs.writeFileSync(out, compileSvelte(fs.readFileSync(componentPath, 'utf8'), componentPath, (s) => files.get(s)));
	// The package picks the server variant of this module outside a browser; load the client one.
	await import(pathToFileURL(path.resolve('node_modules/svelte/src/internal/init-operations.js')).href);
	({ mount, unmount, flushSync } = await import(clientIndex));
	Component = (await import(pathToFileURL(out).href)).default;
});

after(() => {
	fs.rmSync(workDir, { recursive: true, force: true });
	dom.window.close();
});

const settle = async () => {
	for (let i = 0; i < 5; i++) {
		await new Promise((resolve) => setTimeout(resolve, 0));
		flushSync();
	}
};
const $ = (selector) => document.body.querySelector(selector);
// The key can sit in text or in the value property of an input (not visible in innerHTML).
const keyInPage = () =>
	document.body.innerHTML.includes(FULL_KEY) ||
	[...document.body.querySelectorAll('input')].some((input) => input.value.includes(FULL_KEY));
const buttonByText = (text) => [...document.body.querySelectorAll('button')].find((b) => b.textContent.trim() === text);
const click = async (element) => {
	assert.ok(element, 'element to click exists');
	element.dispatchEvent(new window.MouseEvent('click', { bubbles: true }));
	await settle();
};
const render = async () => {
	const target = document.createElement('div');
	document.body.appendChild(target);
	const app = mount(Component, { target });
	await settle();
	return { target, app };
};
const reset = () => {
	document.body.innerHTML = '';
	calls.create = 0;
	calls.remove = 0;
	calls.copied = [];
	api.get = async () => null;
	api.create = async () => ({ api_key: FULL_KEY, ...info() });
	api.remove = async () => true;
};

test('the full key is shown only right after creation and leaves the page when the dialog closes', async () => {
	reset();
	const { app } = await render();

	assert.equal($('[data-testid="api-key-dialog"]'), null, 'no dialog before creating');
	await click(buttonByText('Create new secret key'));

	// Right after creation: full key, warning and copy button.
	assert.equal($('[data-testid="api-key-full"]').value, FULL_KEY);
	assert.match($('[data-testid="api-key-warning"]').textContent, /cannot be shown again/);
	await click(buttonByText('Copy'));
	assert.deepEqual(calls.copied, [FULL_KEY]);

	// After closing: no dialog, no input holding the key, the key text is nowhere in the page.
	await click(buttonByText('Close'));
	assert.equal($('[data-testid="api-key-dialog"]'), null);
	assert.equal($('[data-testid="api-key-full"]'), null);
	assert.ok(!keyInPage(), 'full key is gone from the DOM');
	assert.equal($('[data-testid="api-key-hint"]').textContent, 'sk-…cdef');
	assert.ok(buttonByText('Regenerate') && buttonByText('Delete'));

	// Opening the dialog again is not possible without creating a new key.
	assert.equal(calls.create, 1);
	assert.equal($('[data-testid="api-key-full"]'), null);
	unmount(app);
});

test('a user who already has a key sees hint and metadata, never the full key', async () => {
	reset();
	api.get = async () => info({ expires_at: 1_800_000_000, last_used_at: 1_750_000_000 });
	const { app } = await render();

	assert.equal($('[data-testid="api-key-hint"]').textContent, 'sk-…cdef');
	for (const label of ['Created', 'Expires', 'Last used']) {
		assert.ok(document.body.textContent.includes(label), `${label} is shown`);
	}
	assert.equal($('[data-testid="api-key-dialog"]'), null);
	assert.equal(buttonByText('Create new secret key'), undefined, 'the user does not look like someone without a key');
	unmount(app);
});

test('Regenerate and Delete ask for confirmation naming the immediate effect', async () => {
	reset();
	api.get = async () => info();
	const { app } = await render();

	await click(buttonByText('Regenerate'));
	assert.match($('[data-testid="confirm-dialog"]').textContent, /stops working immediately/);
	assert.equal(calls.create, 0, 'no new key before confirming');
	await click($('[data-testid="confirm-no"]'));
	assert.equal(calls.create, 0, 'cancel keeps the current key');

	await click(buttonByText('Regenerate'));
	await click($('[data-testid="confirm-yes"]'));
	assert.equal(calls.create, 1);
	assert.equal($('[data-testid="api-key-full"]').value, FULL_KEY);
	await click(buttonByText('Close'));
	assert.ok(!keyInPage());

	await click(buttonByText('Delete'));
	assert.match($('[data-testid="confirm-dialog"]').textContent, /stops working immediately/);
	assert.equal(calls.remove, 0, 'no delete before confirming');
	await click($('[data-testid="confirm-yes"]'));
	assert.equal(calls.remove, 1);
	assert.ok(buttonByText('Create new secret key'), 'back to the no-key state');
	unmount(app);
});

test('leaving the screen with the dialog open removes the key from the page', async () => {
	reset();
	const { app } = await render();
	await click(buttonByText('Create new secret key'));
	assert.ok(keyInPage());
	unmount(app);
	await settle();
	assert.ok(!keyInPage());
});
