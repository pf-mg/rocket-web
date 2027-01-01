// Mounts a real Svelte component in jsdom for node:test.
// The component and the local modules it imports (`#lib/...` and relative paths, .svelte and
// .ts) are compiled from source into node_modules/.cache (ignored by git). Imports named in
// `stubs` are replaced by small fakes, so a test fakes only the edges (network, router).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { compile } from 'svelte/compiler';
import ts from 'typescript';
import { JSDOM } from 'jsdom';

const root = path.resolve('.');
const clientIndex = pathToFileURL(path.resolve('node_modules/svelte/src/index-client.js')).href;

let dom = null;
export const installDom = (
	html = '<!doctype html><html><body></body></html>',
	url = 'http://localhost/'
) => {
	if (dom) dom.window.close();
	dom = new JSDOM(html, { pretendToBeVisual: true, url });
	for (const name of Object.getOwnPropertyNames(dom.window)) {
		if (/^[A-Z]/.test(name) && !(name in globalThis)) {
			Object.defineProperty(globalThis, name, {
				value: dom.window[name],
				configurable: true,
				writable: true
			});
		}
	}
	for (const name of ['window', 'document', 'localStorage', 'customElements', 'getComputedStyle']) {
		Object.defineProperty(globalThis, name, {
			value: dom.window[name],
			configurable: true,
			writable: true
		});
	}
	Object.defineProperty(globalThis, 'navigator', {
		value: dom.window.navigator,
		configurable: true,
		writable: true
	});
	// jsdom has no Web Animations: Svelte transitions call element.animate().
	dom.window.Element.prototype.animate = function () {
		return {
			cancel() {},
			finish() {},
			play() {},
			pause() {},
			finished: Promise.resolve(),
			onfinish: null,
			currentTime: 0
		};
	};
	globalThis.requestAnimationFrame = dom.window.requestAnimationFrame.bind(dom.window);
	return dom;
};

export const closeDom = () => {
	dom?.window.close();
	dom = null;
};

const SPEC = /(\bfrom\s*|\bimport\s*\(?\s*)(['"])([^'"]+)\2/g;

/** Compile `entry` (path relative to the repository) and return the loaded component module. */
export const loadComponent = async (entry, { stubs = {}, name = 'component' } = {}) => {
	const workDir = path.resolve(
		'node_modules/.cache/svelte-harness',
		`${name}.${process.pid}.${Date.now()}.${Math.random().toString(36).slice(2, 8)}`
	);
	fs.mkdirSync(workDir, { recursive: true });
	const done = new Map(); // absolute source (or stub spec) -> output file
	let counter = 0;

	const resolveLocal = (spec, fromFile) => {
		let base;
		if (spec.startsWith('#lib/')) base = path.join(root, 'src/lib', spec.slice(5));
		else if (spec.startsWith('.')) base = path.resolve(path.dirname(fromFile), spec);
		else return null;
		return fs.existsSync(base) ? base : null;
	};

	const rewrite = (code, fromFile) =>
		code.replace(SPEC, (match, lead, quote, spec) => {
			if (spec === 'svelte') return `${lead}${quote}${clientIndex}${quote}`;
			let target = null;
			if (spec in stubs) target = build(`stub:${spec}`, stubs[spec], spec.endsWith('.svelte'));
			else {
				const local = resolveLocal(spec, fromFile);
				if (local) target = build(local, fs.readFileSync(local, 'utf8'), local.endsWith('.svelte'));
			}
			return target ? `${lead}${quote}${pathToFileURL(target).href}${quote}` : match;
		});

	function build(key, source, isSvelte) {
		if (done.has(key)) return done.get(key);
		const out = path.join(workDir, `m${counter++}.mjs`);
		done.set(key, out); // set first: cyclic imports resolve to the same file
		const filename = key.startsWith('stub:') ? key.slice(5) : key;
		let code;
		if (isSvelte) {
			code = compile(source, { generate: 'client', runes: true, filename, dev: false }).js.code;
		} else if (filename.endsWith('.ts')) {
			code = ts.transpileModule(source, {
				compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 }
			}).outputText;
		} else {
			code = source;
		}
		fs.writeFileSync(out, rewrite(code, key.startsWith('stub:') ? path.join(root, 'x') : key));
		return out;
	}

	const entryPath = path.resolve(entry);
	const file = build(entryPath, fs.readFileSync(entryPath, 'utf8'), entryPath.endsWith('.svelte'));
	// The package picks the server variant of this module outside a browser; load the client one.
	await import(
		pathToFileURL(path.resolve('node_modules/svelte/src/internal/init-operations.js')).href
	);
	const svelte = await import(clientIndex);
	const module = await import(pathToFileURL(file).href);
	return {
		Component: module.default,
		module,
		mount: svelte.mount,
		unmount: svelte.unmount,
		flushSync: svelte.flushSync,
		/** Load another compiled module of the same graph (for example a store) by its source path. */
		importLocal: (sourcePath) => {
			const key = path.resolve(sourcePath);
			const out = done.get(key);
			if (!out) throw new Error(`not part of the compiled graph: ${sourcePath}`);
			return import(pathToFileURL(out).href);
		},
		cleanup: () => fs.rmSync(workDir, { recursive: true, force: true })
	};
};

/** Let effects and microtasks run. */
export const settle = async (flushSync) => {
	for (let i = 0; i < 5; i++) {
		await new Promise((resolve) => setTimeout(resolve, 0));
		flushSync();
	}
};
