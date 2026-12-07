// Task 2.11 (frontend): example tests per open advisory that Property 2 does not cover.
// **Validates: Requirements 2.6, 2.10**
//
// These are SOURCE-LEVEL checks (static inspection of the Svelte files): the components
// cannot be mounted under node:test. Each check fails on the current code. node:test has no
// strict xfail, so `expectedFailure` wraps each one: the wrapper passes while the check fails
// and turns red as soon as the check holds ("fix landed, replace the wrapper by the plain test").
// Guards (no wrapper) pass today and must keep passing.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const read = (rel) => fs.readFileSync(path.resolve(rel), 'utf8');

const expectedFailure = (name, fixingTask, check) =>
	test(`${name} [expected failure until ${fixingTask}]`, () => {
		let failure = null;
		try {
			check();
		} catch (e) {
			failure = e;
		}
		assert.ok(
			failure,
			`${name} now HOLDS: the fix landed. ${fixingTask} must replace this expected-failure wrapper with the plain test.`
		);
		console.log(`counterexample [${name}]: ${String(failure.message).split('\n')[0]}`);
	});

const CHAT = 'src/lib/components/chat/Chat.svelte';

// Text of the block that starts at `startMarker` up to the next top-level `if (` at the same
// indentation (good enough for these handlers).
const slice = (src, startMarker, len = 400) => {
	const i = src.indexOf(startMarker);
	assert.notEqual(i, -1, `marker not found: ${startMarker}`);
	return src.slice(i, i + len);
};

// GHSA-vmv4-587g-282m: a forged link (?q=...) creates a prompt and sends it on page load.
expectedFailure('GHSA-vmv4: ?q= only fills the input, never submits', 'task 11.4', () => {
	const block = slice(read(CHAT), "if ($page.url.searchParams.get('q'))", 300);
	assert.ok(!/submitPrompt\(/.test(block), `?q= handler submits the prompt:\n${block}`);
});

// GHSA-3vv5-8xxp-4f55: cross-origin postMessage confirmation bypass via action:submit.
test('GHSA-3vv5 guard: postMessage handler ignores other origins', () => {
	const block = slice(read(CHAT), 'const onMessageHandler', 400);
	assert.match(block, /event\.origin\s*!==\s*window\.origin/);
});

expectedFailure('GHSA-3vv5: action:submit and input:prompt:submit need user confirmation', 'task 13.3', () => {
	const src = read(CHAT);
	for (const type of ['action:submit', 'input:prompt:submit']) {
		const block = slice(src, `event.data.type === '${type}'`, 350);
		assert.match(
			block,
			/confirm\(|showConfirm|ConfirmDialog|await\s+requestConfirmation/,
			`'${type}' calls submitPrompt without asking the user:\n${block}`
		);
	}
});

// GHSA-v8qj-hxv7-mgvv: stored XSS in the Mermaid preview.
expectedFailure('GHSA-v8qj: mermaid runs with securityLevel strict and its SVG is sanitized', 'task 13.3', () => {
	const code = read('src/lib/components/chat/Messages/CodeBlock.svelte');
	assert.ok(!/securityLevel:\s*'loose'/.test(code), "mermaid.initialize uses securityLevel: 'loose'");
	assert.match(code, /securityLevel:\s*'strict'/);
	const pan = read('src/lib/components/common/SVGPanZoom.svelte');
	assert.ok(
		!/\{@html\s+svg\}/.test(pan) || /sanitizeHtml/.test(pan),
		'SVGPanZoom inserts the diagram with {@html svg} without sanitizeHtml'
	);
});

// GHSA-j6w6-986j-2m2m: CSRF via image URL. In production WEBUI_BASE_URL is '', and
// ''.startsWith('') is true, so any absolute URL passes the check in ProfileImage.svelte.
expectedFailure('GHSA-j6w6: ProfileImage does not load images from other origins', 'task 13.3', () => {
	const src = read('src/lib/components/chat/Messages/ProfileImage.svelte');
	const constants = read('src/lib/constants.ts');
	assert.match(constants, /WEBUI_BASE_URL\s*=\s*''/, "precondition: WEBUI_BASE_URL is ''");
	const unguarded = /src\.startsWith\(WEBUI_BASE_URL\)/.test(src) && !/WEBUI_BASE_URL\s*&&\s*src\.startsWith/.test(src);
	assert.ok(!unguarded || /safeUrl/.test(src), "src.startsWith(WEBUI_BASE_URL) is always true when WEBUI_BASE_URL is '' (production)");
});
