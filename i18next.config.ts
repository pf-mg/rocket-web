// i18next-cli configuration (successor of i18next-parser).
import { defineConfig } from 'i18next-cli';
import languages from './src/lib/i18n/locales/languages.json' with { type: 'json' };

// Rocket: small local plugin for .svelte files. It keeps only the
// $i18n.t('...') calls (script and markup) and hands them to the extractor as
// plain JavaScript, so no third-party Svelte plugin is needed.
const T_CALL = /(?<![\w.])\$?i18n\s*\.t\(\s*(['"`])((?:\\.|(?!\1)[\s\S])*?)\1/g;
const sveltePlugin = () => ({
name: 'rocket-svelte-t-calls',
onLoad(code: string, path: string) {
if (!path.endsWith('.svelte')) return undefined;
const calls: string[] = [];
for (const m of code.matchAll(T_CALL)) {
if (m[1] === '`' && m[2].includes('${')) continue; // dynamic key
calls.push(`t(${JSON.stringify(m[2].replace(/\\(.)/g, (_s: string, ch: string) => (ch === 'n' ? '\n' : ch === 't' ? '\t' : ch)))});`);
}
return calls.join('\n');
}
});

export default defineConfig({
locales: languages.map((l: { code: string }) => l.code),
extract: {
input: ['src/**/*.{js,ts,svelte}'],
output: 'src/lib/i18n/locales/{{language}}/{{namespace}}.json',
defaultNS: 'translation',
keySeparator: false,
nsSeparator: false,
contextSeparator: '_',
pluralSeparator: '_',
defaultValue: '',
indentation: '\t',
sort: true,
removeUnusedKeys: true
},
plugins: [sveltePlugin()]
});