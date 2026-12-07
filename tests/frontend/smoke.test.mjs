// Smoke test for the frontend test setup (node --test, fast-check, jsdom).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fc from 'fast-check';
import { JSDOM } from 'jsdom';

test('jsdom parses HTML', () => {
	const dom = new JSDOM('<p id="x">hi</p>');
	assert.equal(dom.window.document.getElementById('x').textContent, 'hi');
});

test('fast-check runs 100 examples', () => {
	let runs = 0;
	fc.assert(
		fc.property(fc.string(), (s) => {
			runs++;
			return s.length >= 0;
		}),
		{ numRuns: 100 }
	);
	assert.equal(runs >= 100, true);
});
