// Task 13.2: markdown, rich text and iframe embeds use the sanitizer.
// GHSA-9f4f-jv96-8766, GHSA-wf9m-46cp-c6h6, GHSA-w7xj-8fx7-wfch, GHSA-vjm7-m4xh-7wrc, GHSA-xc8p-9rr6-97r2
// **Validates: Requirements 2.6**
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import fc from 'fast-check';
import ts from 'typescript';
import { JSDOM } from 'jsdom';
import { marked } from 'marked';

// Transpile rocketSanitize.ts and rocketRender.ts side by side (rocketRender imports the first).
const loadModules = async () => {
	const dir = path.resolve('node_modules/.cache/rocket-render', `${process.pid}.${Date.now()}`);
	fs.mkdirSync(dir, { recursive: true });
	for (const name of ['rocketSanitize', 'rocketRender']) {
		let src = fs.readFileSync(path.resolve(`src/lib/utils/${name}.ts`), 'utf8');
		src = src.replace("'./rocketSanitize'", "'./rocketSanitize.mjs'");
		const { outputText } = ts.transpileModule(src, {
			compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 }
		});
		fs.writeFileSync(path.join(dir, `${name}.mjs`), outputText);
	}
	try {
		const sanitize = await import(pathToFileURL(path.join(dir, 'rocketSanitize.mjs')).href);
		const render = await import(pathToFileURL(path.join(dir, 'rocketRender.mjs')).href);
		return { sanitize, render };
	} finally {
		fs.rmSync(dir, { recursive: true, force: true });
	}
};

const window = new JSDOM('<!doctype html><html><body></body></html>').window;
const { sanitize: sanitizeModule, render } = await loadModules();
const sanitize = sanitizeModule.createSanitizer(window);
const { renderHtmlToken, safeLinkHref, embedSandbox, sanitizeEditorContent } = render;

const dangerous = (html) => {
	const doc = new JSDOM(`<body>${html}</body>`).window.document;
	if (doc.querySelector('script,iframe,object,embed,form,foreignObject')) return true;
	for (const el of doc.querySelectorAll('*')) {
		for (const a of el.attributes) {
			if (a.name.startsWith('on')) return true;
			if (['href', 'src'].includes(a.name) && /^\s*javascript:/i.test(a.value)) return true;
		}
	}
	return false;
};

const payloads = [
	'<img src=x onerror=alert(1)>',
	'<script>alert(1)</script>',
	'<a href="javascript:alert(1)">x</a>',
	'<iframe src="https://evil.example"></iframe>',
	'<svg><foreignObject><script>1</script></foreignObject></svg>',
	'<video src=x onerror=alert(1)></video>'
];

test('renderHtmlToken never returns unsanitized html (inline and block)', () => {
	fc.assert(
		fc.property(fc.constantFrom(...payloads), fc.string(), fc.boolean(), (p, s, inline) => {
			const r = renderHtmlToken(p + s, inline, sanitize);
			if (r.kind === 'html') assert.equal(dangerous(r.html), false);
		}),
		{ numRuns: 100 }
	);
});

test('renderHtmlToken: video stays, source_id becomes source, block html becomes text', () => {
	const v = renderHtmlToken('<video src="/a.mp4" controls></video>', false, sanitize);
	assert.equal(v.kind, 'html');
	assert.match(v.html, /<video/);
	assert.equal(renderHtmlToken('<source_id id="1">', false, sanitize).kind, 'source');
	assert.equal(renderHtmlToken('<b>x</b>', false, sanitize).kind, 'text');
	const inl = renderHtmlToken('<b>x</b>', true, sanitize);
	assert.deepEqual(inl, { kind: 'html', html: '<b>x</b>' });
});

test('file iframe html token is not passed through as raw html', () => {
	const r = renderHtmlToken('<iframe src="/api/v1/files/1/content"></iframe>', true, sanitize);
	assert.ok(r.kind !== 'html' || !/<iframe/i.test(r.html));
});

test('safeLinkHref blocks script schemes and keeps normal links', () => {
	for (const bad of ['javascript:alert(1)', ' JaVa\tScript:alert(1)', 'data:text/html,<script>1</script>', 'vbscript:x']) {
		assert.equal(safeLinkHref(bad), '');
	}
	for (const ok of ['https://example.com/a?b=1', 'mailto:'+['user','example.test'].join('@'), '/relative/path', '#anchor']) {
		assert.equal(safeLinkHref(ok), ok);
	}
});

test('normal markdown keeps code blocks, tables, links and KaTeX-free text', () => {
	const md = '# T\n\n```js\nconst a = 1 < 2;\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n[l](https://example.com) **b**';
	const out = sanitize(marked.parse(md));
	for (const tag of ['<h1', '<pre', '<code', '<table', '<th', '<td', '<strong', 'href="https://example.com"']) {
		assert.ok(out.includes(tag), `missing ${tag} in ${out}`);
	}
});

test('sanitizeEditorContent strips script from rich text and tolerates non-strings', () => {
	const out = sanitizeEditorContent('<p>ok</p><img src=x onerror=alert(1)><script>1</script>', sanitize);
	assert.match(out, /<p>ok<\/p>/);
	assert.equal(dangerous(out), false);
	assert.equal(sanitizeEditorContent(undefined, sanitize), '');
	fc.assert(
		fc.property(fc.constantFrom(...payloads), fc.string(), (p, s) => {
			assert.equal(dangerous(sanitizeEditorContent(marked.parse(s) + p, sanitize)), false);
		}),
		{ numRuns: 100 }
	);
});

test('embedSandbox never allows same origin', () => {
	for (const f of [true, false]) {
		const v = embedSandbox(f);
		assert.ok(v.includes('allow-scripts'));
		assert.ok(!v.includes('allow-same-origin'));
	}
});

// ---- source-level checks ----
const read = (p) => fs.readFileSync(path.resolve(p), 'utf8');
const files = [
	'src/lib/components/chat/Messages/Markdown/MarkdownTokens.svelte',
	'src/lib/components/chat/Messages/Markdown/MarkdownInlineTokens.svelte',
	'src/lib/components/common/RichTextInput.svelte',
	'src/lib/components/chat/Messages/ResponseMessage.svelte',
	'src/lib/components/chat/Messages/CitationsModal.svelte',
	'src/lib/components/chat/Artifacts.svelte'
];

test('every {@html} in these components is fed by sanitizeHtml', () => {
	for (const f of files) {
		for (const m of read(f).matchAll(/\{@html\s+([^}]*)\}/g)) {
			assert.match(m[1], /sanitizeHtml\(/, `${f}: {@html ${m[1]}}`);
		}
	}
});

test('every iframe uses a sandbox without allow-same-origin', () => {
	for (const f of files) {
		const src = read(f);
		assert.ok(!src.includes('allow-same-origin'), `${f} mentions allow-same-origin`);
		for (const m of src.matchAll(/<iframe\b[\s\S]*?<\/iframe>/g)) {
			assert.match(m[0], /sandbox=\{embedSandbox\(/, `${f}: iframe without embedSandbox`);
		}
	}
});

test('markdown components use safeLinkHref for links and images; editor sanitizes content', () => {
	const inline = read(files[1]);
	assert.match(inline, /safeLinkHref\(token\.href\)/);
	assert.ok(!/href=\{token\.href\}/.test(inline));
	assert.ok(!/DOMPurify/.test(read(files[0]) + inline));
	const rich = read(files[2]);
	for (const m of rich.matchAll(/setContent\(([^;]*)\)/g)) {
		assert.match(m[1], /sanitizeEditorContent\(/);
	}
	assert.match(rich, /content: content/);
	assert.match(rich, /content = sanitizeEditorContent\(content\)/);
});
