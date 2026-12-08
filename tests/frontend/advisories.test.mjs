// Task 2.11 (frontend): example tests per open advisory that Property 2 does not cover.
// **Validates: Requirements 2.6, 2.10**
//
// These are SOURCE-LEVEL checks (static inspection of the Svelte files): the components
// cannot be mounted under node:test. The pipelines they rely on are exercised for real in
// sanitize.property.test.mjs and html-sinks.test.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const read = (rel) => fs.readFileSync(path.resolve(rel), 'utf8');

const CHAT = 'src/lib/components/chat/Chat.svelte';

// Text of the block that starts at `startMarker`.
const slice = (src, startMarker, len = 400) => {
	const i = src.indexOf(startMarker);
	assert.notEqual(i, -1, `marker not found: ${startMarker}`);
	return src.slice(i, i + len);
};

// GHSA-vmv4-587g-282m: a forged link (?q=...) creates a prompt and sends it on page load.
test('GHSA-vmv4: ?q= only fills the input, never submits', () => {
	const block = slice(read(CHAT), "if ($page.url.searchParams.get('q'))", 300);
	assert.ok(!/submitPrompt\(/.test(block), `?q= handler submits the prompt:\n${block}`);
});

// GHSA-3vv5-8xxp-4f55: cross-origin postMessage confirmation bypass via action:submit.
test('GHSA-3vv5 guard: postMessage handler ignores other origins', () => {
	const block = slice(read(CHAT), 'const onMessageHandler', 400);
	assert.match(block, /event\.origin\s*!==\s*window\.origin/);
});

test('GHSA-3vv5: action:submit and input:prompt:submit need user confirmation', () => {
	const src = read(CHAT);
	for (const type of ['action:submit', 'input:prompt:submit']) {
		const block = slice(src, `event.data.type === '${type}'`, 350);
		assert.match(block, /confirm\(/, `'${type}' calls submitPrompt without asking the user:\n${block}`);
		assert.ok(block.indexOf('confirm(') < block.indexOf('submitPrompt('), `'${type}' confirms after submitting`);
	}
});

// GHSA-v8qj-hxv7-mgvv: stored XSS in the Mermaid preview.
test('GHSA-v8qj: mermaid runs with securityLevel strict and its SVG is shown as an image', () => {
	const code = read('src/lib/components/chat/Messages/CodeBlock.svelte');
	assert.ok(!/securityLevel:\s*'loose'/.test(code), "mermaid.initialize uses securityLevel: 'loose'");
	assert.equal((code.match(/securityLevel:\s*'strict'/g) ?? []).length, 2);
	const pan = read('src/lib/components/common/SVGPanZoom.svelte');
	assert.ok(!/\{@html/.test(pan), 'SVGPanZoom must not insert SVG with {@html}');
	assert.match(pan, /svgToImgSrc/);
});

// GHSA-j6w6-986j-2m2m: CSRF via image URL. In production WEBUI_BASE_URL is '', and
// ''.startsWith('') is true, so any absolute URL passed the old check in ProfileImage.svelte.
test('GHSA-j6w6: ProfileImage does not load images from other origins', () => {
	const src = read('src/lib/components/chat/Messages/ProfileImage.svelte');
	assert.match(read('src/lib/constants.ts'), /WEBUI_BASE_URL\s*=\s*''/, "precondition: WEBUI_BASE_URL is ''");
	assert.ok(!/startsWith\(WEBUI_BASE_URL\)/.test(src), "startsWith(WEBUI_BASE_URL) is always true when it is ''");
	assert.match(src, /safeImageSrc/);
});

test('GHSA-j6w6 / GHSA-v2qm: no avatar uses startsWith(WEBUI_BASE_URL) as its only check', () => {
	const walk = (dir) =>
		fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
			const p = path.join(dir, e.name);
			return e.isDirectory() ? walk(p) : p.endsWith('.svelte') ? [p] : [];
		});
	const offenders = walk('src').filter((f) => /profile_image_url\.startsWith\(WEBUI_BASE_URL\)/.test(fs.readFileSync(f, 'utf8')));
	assert.deepEqual(offenders, []);
});

// KaTeX output is inserted with {@html}: it must run with trust disabled.
test('KaTeX renders with trust: false', () => {
	assert.match(read('src/lib/components/chat/Messages/Markdown/KatexRenderer.svelte'), /trust:\s*false/);
});
