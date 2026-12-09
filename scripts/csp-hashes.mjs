// Rocket: computes the CSP hashes of the inline <script> elements of the built HTML
// and writes build/csp-hashes.json ({"script-src": ["'sha256-...'", ...]}). The backend
// (utils/rocket_security.py) appends them to `script-src`, so the policy needs neither
// 'unsafe-inline' nor 'unsafe-eval'. Runs at the end of `npm run build`.
// Fails when the built HTML has inline event handler attributes (they cannot be hashed
// without 'unsafe-hashes').
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

// Script types the browser executes (or applies) and that CSP governs.
const EXECUTABLE_TYPES = new Set([
	'',
	'module',
	'text/javascript',
	'application/javascript',
	'text/ecmascript',
	'application/ecmascript',
	'importmap',
	'speculationrules'
]);

const TOKEN = /<!--[\s\S]*?-->|<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi;
const TAG = /<([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^>"'])*)>/g;
const HANDLER_ATTR = /(?:^|\s)(on[a-z]+)\s*=/i;

function attrValue(attrs, name) {
	const m = new RegExp(`(?:^|\\s)${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, 'i').exec(attrs);
	return m ? (m[1] ?? m[2] ?? m[3] ?? '') : null;
}

export function sha256Source(text) {
	return `'sha256-${createHash('sha256').update(text, 'utf8').digest('base64')}'`;
}

/** Hash sources of every executable inline script, in document order (exact text between the tags). */
export function inlineScriptHashes(html) {
	const hashes = [];
	for (const m of html.matchAll(TOKEN)) {
		if (m[0].startsWith('<!--')) continue;
		const [, attrs, content] = m;
		if (attrValue(attrs, 'src') !== null) continue;
		const type = (attrValue(attrs, 'type') ?? '').trim().toLowerCase();
		if (!EXECUTABLE_TYPES.has(type)) continue; // data blocks (application/json, ...) are not executed
		if (content.length === 0) continue;
		// The HTML parser normalizes CRLF and CR to LF before the browser hashes the text.
		hashes.push(sha256Source(content.replace(/\r\n?/g, '\n')));
	}
	return hashes;
}

/** Inline event handler attributes (onclick=, onload=, ...) found in markup outside script/style bodies. */
export function inlineHandlers(html) {
	const markup = html
		.replace(/<!--[\s\S]*?-->/g, '')
		.replace(/<script\b([^>]*)>[\s\S]*?<\/script\s*>/gi, '<script$1></script>')
		.replace(/<style\b([^>]*)>[\s\S]*?<\/style\s*>/gi, '<style$1></style>');
	const found = [];
	for (const m of markup.matchAll(TAG)) {
		const h = HANDLER_ATTR.exec(m[2]);
		if (h) found.push(`<${m[1]} ${h[1]}=...>`);
	}
	return found;
}

function htmlFiles(dir) {
	const out = [];
	for (const entry of readdirSync(dir, { withFileTypes: true })) {
		const p = join(dir, entry.name);
		if (entry.isDirectory()) out.push(...htmlFiles(p));
		else if (entry.name.endsWith('.html')) out.push(p);
	}
	return out;
}

/** Scans `buildDir`, writes `<buildDir>/csp-hashes.json` and returns {hashes, files, handlers}. */
export function generate(buildDir) {
	const files = htmlFiles(buildDir).sort();
	if (files.length === 0) throw new Error(`no HTML file in ${buildDir}`);
	const hashes = new Set();
	const handlers = [];
	for (const file of files) {
		const html = readFileSync(file, 'utf8');
		for (const h of inlineScriptHashes(html)) hashes.add(h);
		for (const h of inlineHandlers(html)) handlers.push(`${relative(buildDir, file)}: ${h}`);
	}
	if (handlers.length > 0) {
		throw new Error(
			`inline event handler attributes cannot be covered by the CSP:\n  ${handlers.join('\n  ')}`
		);
	}
	const result = { 'script-src': [...hashes] };
	writeFileSync(join(buildDir, 'csp-hashes.json'), JSON.stringify(result, null, '\t') + '\n');
	return { hashes: result['script-src'], files, handlers };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
	try {
		const buildDir = resolve(process.argv[2] ?? 'build');
		const { hashes, files } = generate(buildDir);
		console.log(`csp-hashes: ${hashes.length} inline script hash(es) from ${files.length} HTML file(s)`);
	} catch (e) {
		console.error(`csp-hashes: ${e.message}`);
		process.exit(1);
	}
}
