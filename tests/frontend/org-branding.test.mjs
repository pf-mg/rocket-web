// Task 12.7: pure helpers of the organization identity and a source-level XSS guard.
// **Validates: Requirements 7.1, 13.6, 13.7, 13.10, 13.11**
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import ts from 'typescript';

const load = async () => {
	const dir = path.resolve('node_modules/.cache/org-branding', `${process.pid}.${Date.now()}`);
	fs.mkdirSync(dir, { recursive: true });
	const src = fs.readFileSync(path.resolve('src/lib/utils/orgBranding.ts'), 'utf8');
	const { outputText } = ts.transpileModule(src, {
		compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 }
	});
	fs.writeFileSync(path.join(dir, 'orgBranding.mjs'), outputText);
	try {
		return await import(pathToFileURL(path.join(dir, 'orgBranding.mjs')).href);
	} finally {
		fs.rmSync(dir, { recursive: true, force: true });
	}
};
const m = await load();

test('pickOrgLogo chooses the variant of the theme and falls back to the other one', () => {
	const both = { light: '/l.svg', dark: '/d.svg' };
	assert.equal(m.pickOrgLogo(both, false), '/l.svg');
	assert.equal(m.pickOrgLogo(both, true), '/d.svg');
	assert.equal(m.pickOrgLogo({ light: '/l.svg', dark: null }, true), '/l.svg');
	assert.equal(m.pickOrgLogo({ light: null, dark: '/d.svg' }, false), '/d.svg');
	assert.equal(m.pickOrgLogo({ light: null, dark: null }, true), null);
});

test('slidePlan: reduced motion or a single image is static, never animated', () => {
	assert.equal(m.slidePlan(5, true, true), 'static');
	assert.equal(m.slidePlan(5, true, false), 'static');
	assert.equal(m.slidePlan(1, false, false), 'static');
	assert.equal(m.slidePlan(0, false, true), 'static');
	assert.equal(m.slidePlan(3, false, true), 'once');
	assert.equal(m.slidePlan(3, false, false), 'loop');
	assert.equal(m.staticSlideIndex(4, true), 3);
	assert.equal(m.staticSlideIndex(4, false), 0);
	assert.equal(m.staticSlideIndex(0, true), 0);
});

test('slide alt falls back to the generic pt-BR text', () => {
	assert.equal(m.slideAlt(''), m.GENERIC_SLIDE_ALT);
	assert.equal(m.slideAlt('   '), m.GENERIC_SLIDE_ALT);
	assert.equal(m.slideAlt(undefined), m.GENERIC_SLIDE_ALT);
	assert.equal(m.slideAlt(' Aerial view '), 'Aerial view');
});

test('parseOrgBranding keeps only same-origin URLs, valid colors and a short name', () => {
	const b = m.parseOrgBranding({
		display_name: ' Example Organization ',
		accent: { light: '#AABBCC', dark: 'red' },
		logos: { light: '/api/v1/rocket/branding/logo-light', dark: 'https://evil.example/x.svg' },
		slides: [
			{ url: '/a.webp', alt: '' },
			{ url: '//evil.example/b.webp', alt: 'x' },
			{ url: 'https://evil.example/c.webp', alt: 'x' },
			{ url: '/d.webp', alt: 'Slide D' }
		]
	});
	assert.equal(b.displayName, 'Example Organization');
	assert.deepEqual(b.accent, { light: '#aabbcc', dark: null });
	assert.deepEqual(b.logos, { light: '/api/v1/rocket/branding/logo-light', dark: null });
	assert.deepEqual(b.slides, [
		{ url: '/a.webp', alt: m.GENERIC_SLIDE_ALT },
		{ url: '/d.webp', alt: 'Slide D' }
	]);
	for (const bad of [null, undefined, 'x', 7, [], {}]) {
		assert.deepEqual(m.parseOrgBranding(bad), m.EMPTY_ORG_BRANDING);
	}
	assert.equal(m.parseOrgBranding({ display_name: 'x'.repeat(61) }).displayName, null);
});

test('brandTitle adds to Rocket and never produces "Rocket web"', () => {
	assert.equal(m.brandTitle(null), 'Rocket');
	assert.equal(m.brandTitle('Example Organization'), 'Rocket · Example Organization');
	assert.ok(!/rocket web/i.test(m.brandTitle('X')));
});

test('accentCss only emits validated hex colors per theme', () => {
	assert.equal(m.accentCss({ light: null, dark: null }), '');
	assert.match(m.accentCss({ light: '#112233', dark: '#445566' }), /--rocket-accent:#112233.*--rocket-accent:#445566/);
	assert.equal(m.accentCss({ light: 'red;}body{x:y', dark: null }), '');
});

test('the organization display name is never rendered as HTML', () => {
	const files = [];
	const walk = (d) => {
		for (const e of fs.readdirSync(d, { withFileTypes: true })) {
			const p = path.join(d, e.name);
			if (e.isDirectory()) walk(p);
			else if (p.endsWith('.svelte')) files.push(p);
		}
	};
	walk('src');
	for (const f of files) {
		const text = fs.readFileSync(f, 'utf8');
		for (const [, expr] of text.matchAll(/\{@html([^}]*)\}/g)) {
			assert.ok(!/orgBranding|displayName|brandTitle/.test(expr), `${f}: {@html${expr}}`);
		}
	}
});
