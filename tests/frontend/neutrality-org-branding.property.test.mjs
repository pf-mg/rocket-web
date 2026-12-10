// Property 6: Arquivo de Org_Branding rastreado reprova a neutralidade.
// **Validates: Requirements 13.22, 13.23**
//
// Para toda lista gerada de caminhos rastreados, o Neutrality_Scan falha se e somente se algum
// caminho está dentro de um diretório `org-branding/` e fora de `docs/org-branding-sample/`.
// Só dados neutros gerados; a pasta local org-branding/ do repositório nunca é lida.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import fc from 'fast-check';
import { run, tracked_org_branding_violations } from '../../scripts/check-neutrality.mjs';

const DIRS = ['org-branding', 'org-branding-sample', 'docs', 'src', 'assets', 'a', 'b'];
const LEAVES = ['logo-light.svg', 'slide-1.png', 'manifest.json', 'readme.md', 'org-branding', 'x.txt'];

const pathArb = fc
	.tuple(fc.array(fc.constantFrom(...DIRS), { maxLength: 4 }), fc.constantFrom(...LEAVES))
	.map(([dirs, leaf]) => [...dirs, leaf].join('/'));
const pathsArb = fc.uniqueArray(pathArb, { maxLength: 8 });

// Oráculo independente: algum diretório (não o nome do arquivo) chamado exatamente `org-branding`.
// A amostra neutra fica em `org-branding-sample`, nome diferente, e nunca é reprovada.
const isViolation = (p) => p.split('/').slice(0, -1).includes('org-branding');

test('tracked_org_branding_violations devolve exatamente os caminhos em org-branding/', () => {
	fc.assert(
		fc.property(pathsArb, (paths) => {
			assert.deepEqual(tracked_org_branding_violations(paths), paths.filter(isViolation));
		}),
		{ numRuns: 300 }
	);
});

test('a amostra docs/org-branding-sample/ nunca reprova', () => {
	fc.assert(
		fc.property(fc.constantFrom(...LEAVES), fc.constantFrom('logo-light.svg', 'slide-1.png'), (a, b) => {
			assert.deepEqual(
				tracked_org_branding_violations([`docs/org-branding-sample/${a}`, `docs/org-branding-sample/${b}`]),
				[]
			);
		}),
		{ numRuns: 50 }
	);
});

test('run() sai com 1 se e somente se há arquivo rastreado em org-branding/ (repositório Git temporário)', () => {
	const base = mkdtempSync(path.join(os.tmpdir(), 'orgbrand-prop-'));
	const termsFile = path.join(base, 'terms.txt'); // lista vazia, fora do repositório temporário
	writeFileSync(termsFile, '# vazio\n');
	const env = { NEUTRALITY_TERMS_FILE: termsFile };
	let counter = 0;
	try {
		fc.assert(
			fc.property(pathsArb, (paths) => {
				const repo = path.join(base, `repo-${counter++}`);
				mkdirSync(repo);
				const git = (...args) => execFileSync('git', args, { cwd: repo, stdio: 'ignore' });
				git('init', '-q');
				for (const p of paths) {
					const abs = path.join(repo, ...p.split('/'));
					try {
						mkdirSync(path.dirname(abs), { recursive: true });
						writeFileSync(abs, 'conteudo neutro\n');
					} catch {
						return; // colisão arquivo/diretório gerada: caso inválido para o sistema de arquivos
					}
				}
				if (paths.length > 0) git('add', '-A');
				const out = [];
				const code = run({ cwd: repo, env, reportDir: '.reports', allowlist: [] }, { out: (m) => out.push(m), err: () => {} });
				const expected = paths.some(isViolation) ? 1 : 0;
				assert.equal(code, expected);
				if (expected === 1) {
					assert.ok(out.some((l) => l.includes('rule=org-branding-tracked')));
				}
			}),
			{ numRuns: 15 }
		);
	} finally {
		rmSync(base, { recursive: true, force: true });
	}
});
