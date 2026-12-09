// Tests for scripts/csp-hashes.mjs (inline script hashes for the CSP).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { JSDOM } from 'jsdom';
import { generate, inlineHandlers, inlineScriptHashes } from '../../scripts/csp-hashes.mjs';

const sha = (s) => `'sha256-${createHash('sha256').update(s, 'utf8').digest('base64')}'`;

test('hashes the exact text of each executable inline script', () => {
	const a = '\n\t\t\tfunction a() { return 1; }\n\t\t';
	const b = '{ import("/x.js").then(() => 1); }';
	const html = `<html><head>
<script src="/static/loader.js" defer></script>
<script>${a}</script>
<script type="application/json">{"k": 1}</script>
<!-- <script>commented()</script> -->
<script type="module">${b}</script>
<script></script>
</head></html>`;
	assert.deepEqual(inlineScriptHashes(html), [sha(a), sha(b)]);
});

test('CRLF in the file is hashed as LF (HTML newline normalization)', () => {
	assert.deepEqual(inlineScriptHashes('<script>a();\r\nb();\rc();</script>'), [sha('a();\nb();\nc();')]);
});

test('detects inline event handler attributes only in markup', () => {
	assert.deepEqual(inlineHandlers('<script>el.onclick = 1; x = "<a onclick=1>"</script><p>onclick=</p>'), []);
	assert.equal(inlineHandlers('<button class="x" onclick="go()">a</button>').length, 1);
	assert.equal(inlineHandlers("<img src=a onerror='x()'>").length, 1);
});

test('generate writes csp-hashes.json and fails on inline handlers', () => {
	const dir = mkdtempSync(join(tmpdir(), 'csp-'));
	try {
		writeFileSync(join(dir, 'index.html'), '<script>a()</script><script>a()</script><script>b()</script>');
		const { hashes } = generate(dir);
		assert.deepEqual(hashes, [sha('a()'), sha('b()')]);
		assert.deepEqual(JSON.parse(readFileSync(join(dir, 'csp-hashes.json'), 'utf8')), {
			'script-src': [sha('a()'), sha('b()')]
		});
		writeFileSync(join(dir, 'other.html'), '<a onclick="x()">y</a>');
		assert.throws(() => generate(dir), /inline event handler/);
	} finally {
		rmSync(dir, { recursive: true, force: true });
	}
});

test('real build: hashes match what a browser computes (script.textContent)', { skip: !existsSync('build/csp-hashes.json') }, () => {
	const html = readFileSync('build/index.html', 'utf8');
	const doc = new JSDOM(html).window.document;
	const expected = [...doc.querySelectorAll('script:not([src])')]
		.filter((s) => s.textContent.length > 0)
		.map((s) => sha(s.textContent));
	const file = JSON.parse(readFileSync('build/csp-hashes.json', 'utf8'));
	assert.deepEqual([...file['script-src']].sort(), [...new Set(expected)].sort());
	assert.ok(file['script-src'].length >= 1);
});
