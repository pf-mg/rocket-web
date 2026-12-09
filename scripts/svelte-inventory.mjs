#!/usr/bin/env node
// Inventário de sintaxe legada do Svelte (Component_Inventory).
//
// Uso:
//   node scripts/svelte-inventory.mjs            grava .audit-reports/svelte-inventory.json e imprime o resumo
//   node scripts/svelte-inventory.mjs --check    sai com código 1 se restar qualquer Legacy_Syntax
//   node scripts/svelte-inventory.mjs --record   também grava docs/svelte5-inventory.md e atualiza a seção
//                                                Component_Inventory de docs/svelte5-migration.md
//
// O varredor não depende da versão do compilador do Svelte: ele remove comentários e
// literais de texto e conta padrões, para funcionar igual antes e depois da migração.

import { readFileSync, writeFileSync, readdirSync, mkdirSync, existsSync } from 'node:fs';
import { join, relative, dirname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = join(ROOT, 'src');
const JSON_OUT = join(ROOT, '.audit-reports', 'svelte-inventory.json');
const DOC_OUT = join(ROOT, 'docs', 'svelte5-inventory.md');
const RECORD = join(ROOT, 'docs', 'svelte5-migration.md');
const MARK_START = '<!-- inventory:start -->';
const MARK_END = '<!-- inventory:end -->';

export const LEGACY_KEYS = [
	'exportLet',
	'exportLetModule',
	'reactive',
	'onDirective',
	'slot',
	'slotAttr',
	'createEventDispatcher',
	'beforeUpdate',
	'afterUpdate',
	'newComponent',
	'props$$',
	'restProps$$',
	'slots$$'
];

const THIRD_PARTY_EXTRA = ['bits-ui', 'paneforge', '@xyflow/svelte', 'svelte-sonner', 'svelte-confetti'];

/** Remove comentários e, opcionalmente, o conteúdo de strings. Preserva quebras de linha. */
export function strip(src, { strings }) {
	let out = '';
	let i = 0;
	const n = src.length;
	const blank = (s) => s.replace(/[^\n]/g, ' ');
	while (i < n) {
		const c = src[i];
		const d = src[i + 1];
		if (c === '/' && d === '/') {
			let j = src.indexOf('\n', i);
			if (j < 0) j = n;
			out += blank(src.slice(i, j));
			i = j;
		} else if (c === '/' && d === '*') {
			let j = src.indexOf('*/', i + 2);
			j = j < 0 ? n : j + 2;
			out += blank(src.slice(i, j));
			i = j;
		} else if (c === '"' || c === "'" || c === '`') {
			let j = i + 1;
			while (j < n && src[j] !== c) {
				if (src[j] === '\\') j++;
				else if (c !== '`' && src[j] === '\n') break;
				j++;
			}
			j = Math.min(j + 1, n);
			out += strings ? src.slice(i, j) : c + blank(src.slice(i + 1, j - 1)) + (src[j - 1] === c ? c : '');
			i = j;
		} else {
			out += c;
			i++;
		}
	}
	return out;
}

const count = (re, s) => (s.match(re) || []).length;

function emptyCounts() {
	return Object.fromEntries(LEGACY_KEYS.map((k) => [k, 0]));
}

/** Analisa o código de um bloco <script> ou de um arquivo .ts. */
function analyzeScript(code, { module, isSvelte }) {
	const noStr = strip(code, { strings: false });
	const withStr = strip(code, { strings: true });
	const c = emptyCounts();
	const exp = count(/(?:^|[;{}\s])export\s+let\s/g, noStr);
	if (module) c.exportLetModule += exp;
	else c.exportLet += exp;
	if (isSvelte) c.reactive += count(/(?:^|[;{}])[ \t]*\$:/gm, noStr);
	c.createEventDispatcher += count(/\bcreateEventDispatcher\b/g, noStr);
	c.beforeUpdate += count(/\bbeforeUpdate\b/g, noStr);
	c.afterUpdate += count(/\bafterUpdate\b/g, noStr);
	c.props$$ += count(/\$\$props\b/g, noStr);
	c.restProps$$ += count(/\$\$restProps\b/g, noStr);
	c.slots$$ += count(/\$\$slots\b/g, noStr);

	const imports = [];
	const importRe = /\bimport\s+(?:type\s+)?([\s\S]*?)\s*from\s*['"]([^'"]+)['"]|\bimport\s*['"]([^'"]+)['"]/g;
	const components = new Set();
	let m;
	while ((m = importRe.exec(withStr))) {
		const spec = m[2] ?? m[3];
		imports.push(spec);
		if (m[2] && m[2].trim().startsWith('type ') === false) {
			const def = /^\s*([A-Za-z_$][\w$]*)\s*(?:,|$)/.exec(m[1]);
			if (def && /\.svelte$/.test(spec)) components.add(def[1]);
		}
	}
	for (const name of components) {
		c.newComponent += count(new RegExp(`\\bnew\\s+${name.replace(/\$/g, '\\$')}\\s*\\(`, 'g'), noStr);
	}
	const runes = count(/\$(?:props|state|derived|effect|bindable|inspect|host)\b/g, noStr);
	return { counts: c, imports, runes };
}

/** Percorre as tags do markup e devolve o texto de cada uma (respeita aspas e chaves). */
function* tags(markup) {
	const n = markup.length;
	let i = 0;
	while (i < n) {
		const lt = markup.indexOf('<', i);
		if (lt < 0) return;
		if (!/[A-Za-z]/.test(markup[lt + 1] ?? '')) {
			i = lt + 1;
			continue;
		}
		let j = lt + 1;
		let depth = 0;
		let quote = null;
		while (j < n) {
			const ch = markup[j];
			if (quote) {
				if (ch === quote) quote = null;
			} else if (depth > 0) {
				if (ch === '{') depth++;
				else if (ch === '}') depth--;
				else if (ch === '"' || ch === "'" || ch === '`') {
					const e = markup.indexOf(ch, j + 1);
					if (e > 0) j = e;
				}
			} else if (ch === '{') depth = 1;
			else if (ch === '"' || ch === "'") quote = ch;
			else if (ch === '>') break;
			j++;
		}
		yield markup.slice(lt, j + 1);
		i = j + 1;
	}
}

function analyzeMarkup(markup) {
	const c = emptyCounts();
	const noComments = markup.replace(/<!--[\s\S]*?-->/g, (s) => s.replace(/[^\n]/g, ' '));
	for (const tag of tags(noComments)) {
		if (/^<slot[\s/>]/.test(tag)) c.slot++;
		// remove os valores entre aspas e chaves para não casar texto dentro de valores
		const attrs = tag.replace(/"[^"]*"|'[^']*'/g, '""');
		c.onDirective += count(/\son:[A-Za-z][\w-]*/g, attrs);
		if (!/^<slot[\s/>]/.test(tag)) c.slotAttr += count(/\sslot\s*=/g, tag.replace(/\{[^}]*\}/g, ''));
	}
	// $$props etc. podem aparecer em expressões do markup
	c.props$$ += count(/\$\$props\b/g, noComments);
	c.restProps$$ += count(/\$\$restProps\b/g, noComments);
	c.slots$$ += count(/\$\$slots\b/g, noComments);
	return c;
}

function sum(a, b) {
	for (const k of LEGACY_KEYS) a[k] += b[k];
	return a;
}

function thirdPartyList() {
	const pkg = JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8'));
	const deps = Object.keys({ ...pkg.dependencies, ...pkg.devDependencies });
	const set = new Set(THIRD_PARTY_EXTRA);
	for (const d of deps) {
		if (/svelte/i.test(d) && d !== 'svelte' && !d.startsWith('@sveltejs/kit') && !d.startsWith('@sveltejs/adapter') && !d.startsWith('@sveltejs/vite-plugin') && d !== 'svelte-check' && !/eslint|prettier|preprocess/.test(d)) set.add(d);
	}
	return [...set];
}

export function analyzeFile(rel, text, thirdParty) {
	const isSvelte = rel.endsWith('.svelte');
	const counts = emptyCounts();
	let runes = 0;
	let imports = [];
	if (isSvelte) {
		let markup = text;
		const blockRe = /<script\b([^>]*)>([\s\S]*?)<\/script>/g;
		let m;
		while ((m = blockRe.exec(text))) {
			const module = /\bcontext\s*=\s*["']module["']|\bmodule\b(?!\s*=)/.test(m[1]);
			const r = analyzeScript(m[2], { module, isSvelte: true });
			sum(counts, r.counts);
			runes += r.runes;
			imports = imports.concat(r.imports);
		}
		markup = markup.replace(/<script\b[^>]*>[\s\S]*?<\/script>/g, (s) => s.replace(/[^\n]/g, ' '));
		markup = markup.replace(/<style\b[^>]*>[\s\S]*?<\/style>/g, (s) => s.replace(/[^\n]/g, ' '));
		sum(counts, analyzeMarkup(markup));
	} else {
		const r = analyzeScript(text, { module: false, isSvelte: false });
		sum(counts, r.counts);
		runes += r.runes;
		imports = r.imports;
	}
	const libs = [...new Set(imports.map((s) => thirdParty.find((t) => s === t || s.startsWith(t + '/'))).filter(Boolean))].sort();
	const legacyTotal = LEGACY_KEYS.reduce((t, k) => t + counts[k], 0);
	const state = legacyTotal > 0 ? 'pendente' : runes > 0 ? 'migrado' : 'sem sintaxe legada';
	return { path: rel, counts, runes, third_party: libs, legacy_total: legacyTotal, state };
}

function* walk(dir) {
	for (const e of readdirSync(dir, { withFileTypes: true })) {
		const p = join(dir, e.name);
		if (e.isDirectory()) yield* walk(p);
		else if (e.name.endsWith('.svelte') || e.name.endsWith('.ts')) yield p;
	}
}

export function buildInventory() {
	const thirdParty = thirdPartyList();
	const files = [];
	for (const p of walk(SRC)) {
		const rel = relative(ROOT, p).split(sep).join('/');
		files.push(analyzeFile(rel, readFileSync(p, 'utf8'), thirdParty));
	}
	files.sort((a, b) => a.path.localeCompare(b.path));
	return files;
}

function groupOf(path) {
	const parts = path.split('/');
	parts.pop();
	const depth = path.startsWith('src/lib/components/') ? 4 : 3;
	return parts.slice(0, depth).join('/') || 'src';
}

function summarize(files) {
	const total = emptyCounts();
	const states = { pendente: 0, migrado: 0, 'sem sintaxe legada': 0 };
	const groups = {};
	const libs = {};
	let svelteFiles = 0;
	for (const f of files) {
		sum(total, f.counts);
		states[f.state]++;
		if (f.path.endsWith('.svelte')) svelteFiles++;
		const g = (groups[groupOf(f.path)] ??= { files: 0, pendente: 0, migrado: 0, limpo: 0, counts: emptyCounts() });
		g.files++;
		g[f.state === 'pendente' ? 'pendente' : f.state === 'migrado' ? 'migrado' : 'limpo']++;
		sum(g.counts, f.counts);
		for (const l of f.third_party) libs[l] = (libs[l] ?? 0) + 1;
	}
	const filesWith = Object.fromEntries(LEGACY_KEYS.map((k) => [k, files.filter((f) => f.counts[k] > 0).length]));
	return { total, states, groups, libs, svelteFiles, filesWith, files: files.length };
}

const HEAD = ['export let', 'export let (module)', '$:', 'on:', '<slot', 'slot=', 'createEventDispatcher', 'beforeUpdate', 'afterUpdate', 'new Component()', '$$props', '$$restProps', '$$slots'];

function summaryMarkdown(s) {
	const L = [];
	L.push(`Arquivos varridos em \`src/\`: ${s.files} (${s.svelteFiles} \`.svelte\`). Estado: ${s.states.pendente} pendentes, ${s.states.migrado} migrados, ${s.states['sem sintaxe legada']} sem sintaxe legada.`);
	L.push('');
	L.push('| Sintaxe legada | Ocorrências | Arquivos |');
	L.push('| --- | ---: | ---: |');
	LEGACY_KEYS.forEach((k, i) => L.push(`| \`${HEAD[i]}\` | ${s.total[k]} | ${s.filesWith[k]} |`));
	L.push('');
	L.push('| Diretório | Arquivos | Pendentes | Migrados | Sem sintaxe legada | Ocorrências de sintaxe legada |');
	L.push('| --- | ---: | ---: | ---: | ---: | ---: |');
	for (const [g, v] of Object.entries(s.groups).sort()) {
		const occ = LEGACY_KEYS.reduce((t, k) => t + v.counts[k], 0);
		L.push(`| \`${g}\` | ${v.files} | ${v.pendente} | ${v.migrado} | ${v.limpo} | ${occ} |`);
	}
	L.push('');
	L.push('Bibliotecas Svelte de terceiros (arquivos que importam):');
	L.push('');
	L.push('| Biblioteca | Arquivos |');
	L.push('| --- | ---: |');
	for (const [l, n] of Object.entries(s.libs).sort((a, b) => b[1] - a[1])) L.push(`| \`${l}\` | ${n} |`);
	return L.join('\n');
}

function fileTable(files) {
	const L = ['| Arquivo | Estado | Legado | Bibliotecas |', '| --- | --- | ---: | --- |'];
	for (const f of files) {
		if (f.state === 'sem sintaxe legada' && !f.third_party.length) continue;
		L.push(`| \`${f.path}\` | ${f.state} | ${f.legacy_total} | ${f.third_party.join(', ')} |`);
	}
	return L.join('\n');
}

function today() {
	return new Date().toISOString().slice(0, 10);
}

function main() {
	const args = new Set(process.argv.slice(2));
	const files = buildInventory();
	const s = summarize(files);

	mkdirSync(dirname(JSON_OUT), { recursive: true });
	writeFileSync(JSON_OUT, JSON.stringify({ generated: new Date().toISOString(), summary: s, files }, null, 2) + '\n');

	if (args.has('--record')) {
		const doc = [
			'# Inventário de componentes Svelte (tabela completa)',
			'',
			`Gerado por \`node scripts/svelte-inventory.mjs --record\` em ${today()}. Lista os arquivos pendentes, migrados e os que usam bibliotecas Svelte de terceiros. Arquivos sem sintaxe legada e sem biblioteca de terceiros ficam fora da tabela, mas estão no JSON.`,
			'',
			summaryMarkdown(s),
			'',
			'## Por arquivo',
			'',
			fileTable(files),
			''
		].join('\n');
		writeFileSync(DOC_OUT, doc);
		let rec = readFileSync(RECORD, 'utf8');
		const block = `${MARK_START}\nInventário gerado por \`scripts/svelte-inventory.mjs\` em ${today()}. A tabela por arquivo está em \`docs/svelte5-inventory.md\`.\n\n${summaryMarkdown(s)}\n${MARK_END}`;
		if (rec.includes(MARK_START)) {
			rec = rec.replace(new RegExp(`${MARK_START}[\\s\\S]*?${MARK_END}`), () => block);
		} else {
			rec = rec.replace(/\nPendente \(tarefa 2\.1\)\.\n/, () => `\n${block}\n`);
		}
		writeFileSync(RECORD, rec);
	}

	if (args.has('--check')) {
		const bad = files.filter((f) => f.legacy_total > 0);
		if (bad.length) {
			console.error(`Legacy_Syntax encontrada em ${bad.length} arquivo(s):`);
			for (const f of bad) {
				const detail = LEGACY_KEYS.filter((k) => f.counts[k] > 0).map((k) => `${k}=${f.counts[k]}`).join(' ');
				console.error(`  ${f.path}: ${detail}`);
			}
			process.exit(1);
		}
		console.log('Nenhuma Legacy_Syntax encontrada.');
		return;
	}

	console.log(summaryMarkdown(s));
	console.log(`\nJSON: ${relative(ROOT, JSON_OUT)}`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) main();
