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
// After the fix (task 13.1) src/lib/utils/rocketSanitize.js (a JS build of rocketSanitize.ts,
// exporting sanitizeHtml and safeUrl) must exist. When it does, this file uses
// sanitizeHtml(marked.parse(x)) as the pipeline and runs the property as a plain test.
// TASK 13: delete the expectedFailure branch below and keep only the plain property.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import fc from 'fast-check';
import { JSDOM } from 'jsdom';
import createDOMPurify from 'dompurify';
import { marked } from 'marked';

const window = new JSDOM('<!doctype html><html><body></body></html>').window;
const DOMPurify = createDOMPurify(window);

const rocketPath = path.resolve('src/lib/utils/rocketSanitize.js');
const rocket = fs.existsSync(rocketPath) ? await import(pathToFileURL(rocketPath).href) : null;

const sanitizeResponseContent = (c) =>
	c
		.replace(/<\|[a-z]*$/, '')
		.replace(/<\|[a-z]+\|$/, '')
		.replace(/<$/, '')
		.replaceAll(/<\|[a-z]+\|>/g, ' ')
		.replaceAll('<', '&lt;')
		.replaceAll('>', '&gt;')
		.trim();

const pipelines = rocket
	? { rocket: (x) => rocket.sanitizeHtml(marked.parse(x)) }
	: {
			banner: (x) => marked.parse(DOMPurify.sanitize(x)),
			placeholder: (x) => marked.parse(sanitizeResponseContent(x)),
			notification: (x) => DOMPurify.sanitize(marked.parse(x))
		};
const sanitizeOnly = rocket ? rocket.sanitizeHtml : (h) => DOMPurify.sanitize(h);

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
const run = (name, render) =>
	fc.check(
		fc.property(input, (x) => {
			const v = violations(render(x));
			if (v.length) throw new Error(`${v.join(', ')} <- ${JSON.stringify(x)}`);
		}),
		{ numRuns: 200 }
	);

for (const [name, render] of Object.entries(pipelines)) {
	if (rocket) {
		test(`Property 2 (${name}): output has no script, forbidden elements or unsafe URL schemes`, () => {
			fc.assert(
				fc.property(input, (x) => violations(render(x)).length === 0),
				{ numRuns: 200 }
			);
		});
	} else {
		// Exploration: the property must currently FAIL for the vulnerable pipelines.
		// 'notification' has the right order, but default DOMPurify keeps <form>, which Requirement 2.6 forbids.
		const expectFail = true;
		test(`Property 2 (${name}) [current code, ${expectFail ? 'expected failure' : 'holds'}]`, () => {
			const r = run(name, render);
			if (expectFail) {
				assert.equal(r.failed, true, `Property 2 now HOLDS for "${name}": the fix landed. Task 13 must replace this expected-failure wrapper with the plain property.`);
				console.log(`counterexample [${name}]:`, String(r.counterexample?.[0]), '\n', r.errorInstance?.message);
			} else {
				assert.equal(r.failed, false, r.errorInstance?.message);
			}
		});
	}
}

test('Property 2: sanitizeHtml is idempotent', () => {
	fc.assert(
		fc.property(input, (x) => {
			const once = sanitizeOnly(marked.parse(x));
			return sanitizeOnly(once) === once;
		}),
		{ numRuns: 200 }
	);
});
