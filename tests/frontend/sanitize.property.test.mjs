// Property 2: Sanitização não deixa script.
// **Validates: Requirements 2.6**
//
// Pipelines under test (all produce HTML that components insert with {@html}):
//  - banner:      src/lib/components/common/Banner.svelte:87
//                 marked.parse(DOMPurify.sanitize(banner.content))   (sanitize BEFORE convert)
//  - placeholder: src/lib/components/chat/Placeholder.svelte:161 + src/lib/utils/index.ts sanitizeResponseContent
//                 marked.parse(escape '<' and '>' of the text)       (no sanitizer, links unfiltered)
//  - notification: src/lib/components/NotificationToast.svelte:50
//                 DOMPurify.sanitize(marked(content))                (correct order, default DOMPurify)
// marked 9.1.6 and DOMPurify 3.5.1 run with default options, as in the app.
//
// Task 13.1 added src/lib/utils/rocketSanitize.ts. It is transpiled on the fly (see
// helpers/load-rocket-sanitize.mjs), so no generated .js is kept in the source tree.
// The pipeline sanitizeHtml(marked.parse(x)) runs as a plain property. The three legacy
// pipelines stay as expected-failure wrappers until tasks 13.2/13.3 rewire Banner, Placeholder
// and NotificationToast; then replace each wrapper with the plain property.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fc from 'fast-check';
import { JSDOM } from 'jsdom';
import createDOMPurify from 'dompurify';
import { marked } from 'marked';
import { loadRocketSanitize } from './helpers/load-rocket-sanitize.mjs';

const window = new JSDOM('<!doctype html><html><body></body></html>').window;
const DOMPurify = createDOMPurify(window);

const rocketModule = await loadRocketSanitize();
const { safeUrl, createSanitizer } = rocketModule;
const sanitizeHtml = createSanitizer(window);

const sanitizeResponseContent = (c) =>
	c
		.replace(/<\|[a-z]*$/, '')
		.replace(/<\|[a-z]+\|$/, '')
		.replace(/<$/, '')
		.replaceAll(/<\|[a-z]+\|>/g, ' ')
		.replaceAll('<', '&lt;')
		.replaceAll('>', '&gt;')
		.trim();

const legacyPipelines = {
	banner: (x) => marked.parse(DOMPurify.sanitize(x)),
	placeholder: (x) => marked.parse(sanitizeResponseContent(x)),
	notification: (x) => DOMPurify.sanitize(marked.parse(x))
};

// ---- checker -------------------------------------------------------------
const FORBIDDEN_TAGS = ['script', 'iframe', 'object', 'embed', 'form', 'foreignobject'];
const URL_ATTRS = ['href', 'src', 'xlink:href', 'action', 'formaction', 'data', 'poster'];

const schemeOk = (raw) => {
	const v = raw.replace(/[\u0000-\u0020\u007f-\u009f]+/g, '').toLowerCase();
	const m = v.match(/^([a-z][a-z0-9+.-]*):/);
	if (!m) return true; // relative
	if (['http', 'https', 'mailto'].includes(m[1])) return true;
	return /^data:image\/(png|jpeg|webp|gif)[;,]/.test(v);
};

const violations = (html) => {
	const doc = new JSDOM(`<!doctype html><body>${html}`).window.document; // scripts not executed
	const out = [];
	for (const el of doc.body.querySelectorAll('*')) {
		const tag = el.localName.toLowerCase();
		if (FORBIDDEN_TAGS.includes(tag)) out.push(`<${tag}>`);
		for (const a of Array.from(el.attributes)) {
			const n = a.name.toLowerCase();
			if (n.startsWith('on')) out.push(`attr ${n}`);
			if (URL_ATTRS.includes(n) && !schemeOk(a.value)) out.push(`${n}=${JSON.stringify(a.value)}`);
		}
	}
	return out;
};

// ---- generators ----------------------------------------------------------
const mangle = (s) =>
	fc.tuple(fc.array(fc.boolean(), { minLength: s.length, maxLength: s.length }), fc.constantFrom('', '\t', '\n', ' ')).map(
		([flags, sep]) => s.split('').map((c, i) => (flags[i] ? c.toUpperCase() : c)).join('').replace(/^(.{2})/, `$1${sep}`)
	);
const badScheme = fc
	.constantFrom('javascript:alert(1)', 'vbscript:msgbox(1)', 'data:text/html,<script>alert(1)</script>', 'data:image/svg+xml,<svg onload=alert(1)>', '&#106;avascript:alert(1)', 'java&#x09;script:alert(1)')
	.chain(mangle);
const text = fc.string({ maxLength: 20 });
const mdLink = fc.tuple(text, badScheme, fc.boolean()).map(([t, u, img]) => `${img ? '!' : ''}[${t}](${u})`);
const autolink = badScheme.map((u) => `<${u}>`);
const rawHtml = fc.constantFrom(
	'<script>alert(1)</script>',
	'<iframe src="javascript:alert(1)"></iframe>',
	'<object data="javascript:alert(1)"></object>',
	'<embed src="javascript:alert(1)">',
	'<form action="javascript:alert(1)"><button>x</button></form>',
	'<svg><foreignObject><script>alert(1)</script></foreignObject></svg>',
	'<img src=x onerror=alert(1)>',
	'<a href="javascript:alert(1)" onclick="alert(1)">x</a>',
	'<div style="background:url(javascript:alert(1))">x</div>',
	'<p onmouseover=alert(1)>x</p>'
);
const part = fc.oneof(text, mdLink, autolink, rawHtml);
const input = fc.array(part, { minLength: 1, maxLength: 5 }).map((a) => a.join(' '));

// ---- properties ----------------------------------------------------------
const run = (render) =>
	fc.check(
		fc.property(input, (x) => {
			const v = violations(render(x));
			if (v.length) throw new Error(`${v.join(', ')} <- ${JSON.stringify(x)}`);
		}),
		{ numRuns: 200 }
	);

test('Property 2 (rocket): sanitizeHtml(marked.parse(x)) has no script, forbidden elements or unsafe URL schemes', () => {
	const r = run((x) => sanitizeHtml(marked.parse(x)));
	assert.equal(r.failed, false, r.errorInstance?.message);
});

for (const [name, render] of Object.entries(legacyPipelines)) {
	// Exploration: the property must currently FAIL for the legacy pipelines.
	// 'notification' has the right order, but default DOMPurify keeps <form>, which Requirement 2.6 forbids.
	test(`Property 2 (${name}) [current code, expected failure]`, () => {
		const r = run(render);
		assert.equal(r.failed, true, `Property 2 now HOLDS for "${name}": the fix landed. Replace this expected-failure wrapper with the plain property.`);
		console.log(`counterexample [${name}]:`, String(r.counterexample?.[0]), '\n', r.errorInstance?.message);
	});
}

test('Property 2: sanitizeHtml is idempotent', () => {
	fc.assert(
		fc.property(input, (x) => {
			const once = sanitizeHtml(marked.parse(x));
			return sanitizeHtml(once) === once;
		}),
		{ numRuns: 300 }
	);
});

test('safeUrl: allows http, https, mailto, relative and raster data images', () => {
	for (const u of ['http://a.b/c', 'HTTPS://a.b', 'mailto:a@b.c', '/x/y', 'x/y:z', '#top', '?q=1', 'data:image/png;base64,AAAA', 'data:image/WEBP;base64,AA'])
		assert.equal(safeUrl(u), u, u);
});

test('safeUrl: rejects dangerous schemes and their obfuscated variants', () => {
	for (const u of [
		'javascript:alert(1)',
		'JaVaScRiPt:alert(1)',
		' \tjava\nscript:alert(1)',
		'\u0001javascript:alert(1)',
		'&#106;avascript:alert(1)',
		'java&#x09;script:alert(1)',
		'javascript&colon;alert(1)',
		'vbscript:msgbox(1)',
		'data:text/html,<script>alert(1)</script>',
		'data:image/svg+xml,<svg onload=alert(1)>',
		'DATA:image/svg+xml;base64,AAAA',
		'file:///etc/passwd',
		null,
		undefined,
		42
	])
		assert.equal(safeUrl(u), '', String(u));
});

test('sanitizeHtml: instances are independent and the global DOMPurify is untouched', () => {
	const other = createSanitizer(new JSDOM('<!doctype html><body></body>').window);
	const html = '<a href="javascript:alert(1)" onclick="x()">a</a><img src="data:image/svg+xml,x">';
	assert.equal(sanitizeHtml(html), other(html));
	assert.ok(!/javascript|onclick|svg/.test(other(html)));
	// DOMPurify instance created by the test has no rocket hook: it keeps a style attribute.
	assert.ok(DOMPurify.sanitize('<p style="color:red">a</p>').includes('style'));
});
