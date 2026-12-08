// Task 13.3: every {@html ...} in src/ is fed by the sanitizer or is on an explicit, justified allowlist.
// Also covers the avatar / SVG helpers in rocketRender.ts.
// GHSA-gf5m, GHSA-cqp4, GHSA-fq3v, GHSA-jwf8, GHSA-hcwp, GHSA-v8qj, GHSA-r29h, GHSA-j6w6, GHSA-v2qm
// **Validates: Requirements 2.6**
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import fc from 'fast-check';
import { JSDOM } from 'jsdom';
import { loadRocketModules } from './helpers/load-rocket-modules.mjs';

const { sanitize: sanitizeModule, render } = await loadRocketModules();
const window = new JSDOM('<!doctype html><body></body>').window;
const sanitize = sanitizeModule.createSanitizer(window);

// An {@html} expression is accepted when it calls one of these helpers (all end in the sanitizer).
const SAFE_CALLS = /^(sanitizeHtml|renderMarkdownHtml|renderHtmlToken|sanitizeEditorContent)\(|rendered\.html$/;

// Explicit exceptions, each with the reason the content is not attacker-controlled HTML.
const ALLOWLIST = {
	'src/lib/components/chat/Messages/Markdown/KatexRenderer.svelte':
		'KaTeX output with trust: false and throwOnError: false: KaTeX escapes the input and produces only its own spans/MathML'
};

const walk = (dir) =>
	fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
		const p = path.join(dir, e.name);
		return e.isDirectory() ? walk(p) : p.endsWith('.svelte') ? [p] : [];
	});

const sinks = walk('src').flatMap((file) => {
	const src = fs.readFileSync(file, 'utf8');
	return [...src.matchAll(/\{@html\s+([\s\S]*?)\}\s*(?:\r?\n|<|$)/g)].map((m) => ({
		file: file.split(path.sep).join('/'),
		expr: m[1].trim()
	}));
});

test('there are {@html} sinks to check', () => assert.ok(sinks.length >= 8));

test('every {@html} in src/ is sanitized or allowlisted with a justification', () => {
	const bad = sinks.filter((s) => !SAFE_CALLS.test(s.expr) && !ALLOWLIST[s.file]);
	assert.deepEqual(bad, [], 'unsanitized {@html} sinks');
});

test('allowlist entries are real sinks and carry a justification', () => {
	for (const [file, why] of Object.entries(ALLOWLIST)) {
		assert.ok(why.length > 20, file);
		assert.ok(sinks.some((s) => s.file === file), `${file} no longer has {@html}: remove it from the allowlist`);
	}
});

test('no component imports the default DOMPurify for {@html} input (single sanitizer)', () => {
	for (const s of sinks) assert.ok(!/DOMPurify/.test(s.expr), `${s.file}: ${s.expr}`);
});

const bad = [
	'<img src=x onerror=alert(1)>',
	'<form action="javascript:alert(1)"><button>x</button></form>',
	'<script>alert(1)</script>',
	'[x](javascript:alert(1))'
];

test('renderMarkdownHtml converts first, then sanitizes (banner, placeholder, notification)', async () => {
	const { marked } = await import('marked');
	for (const p of bad) {
		const html = render.renderMarkdownHtml(p, marked.parse, sanitize);
		assert.ok(!/<script|<form|onerror|javascript:/i.test(html), html);
	}
	assert.match(render.renderMarkdownHtml('**hi**', marked.parse, sanitize), /<strong>hi<\/strong>/);
	assert.equal(render.renderMarkdownHtml(undefined, marked.parse, sanitize), '');
});

test('safeImageSrc: only same-origin paths, raster data images and Gravatar pass', () => {
	for (const ok of ['/user.png', '/static/favicon.png', 'data:image/png;base64,AAAA', 'https://www.gravatar.com/avatar/abc?d=x'])
		assert.equal(render.safeImageSrc(ok), ok);
	for (const badUrl of [
		'https://evil.example/x.png',
		'http://169.254.169.254/latest',
		'//evil.example/x.png',
		'/\\evil.example/x.png',
		'javascript:alert(1)',
		'data:image/svg+xml,<svg onload=alert(1)>',
		'data:text/html,<script>',
		'',
		null,
		undefined,
		42
	])
		assert.equal(render.safeImageSrc(badUrl), '/user.png', String(badUrl));
	assert.equal(render.safeImageSrc('https://evil.example/x.png', '/static/favicon.png'), '/static/favicon.png');
});

test('safeImageSrc property: result is always the fallback or an allowed URL', () => {
	fc.assert(
		fc.property(fc.string(), (u) => {
			const r = render.safeImageSrc(u, '/fb');
			return r === '/fb' || r === u;
		}),
		{ numRuns: 300 }
	);
	fc.assert(
		fc.property(fc.webUrl(), (u) => render.safeImageSrc(u, '/fb') === '/fb' || u.startsWith('https://www.gravatar.com/avatar/')),
		{ numRuns: 200 }
	);
});

test('safeCssImageUrl cannot break out of url(...)', () => {
	fc.assert(
		fc.property(fc.string(), (u) => !/['()\s]/.test(render.safeCssImageUrl(`/${u}`))),
		{ numRuns: 300 }
	);
	assert.equal(render.safeCssImageUrl("/a');x:url('"), '/a%27%29;x:url%28%27');
});

test('svgToImgSrc: SVG text becomes an inert data: URI (no markup left in it)', () => {
	const uri = render.svgToImgSrc('<svg onload="alert(1)"><script>alert(1)</script></svg>');
	assert.match(uri, /^data:image\/svg\+xml;charset=utf-8,/);
	assert.ok(!/[<>"]/.test(uri));
	assert.equal(render.svgToImgSrc(undefined), 'data:image/svg+xml;charset=utf-8,');
});
