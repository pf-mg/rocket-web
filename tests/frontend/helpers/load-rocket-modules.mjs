// Loads rocketSanitize.ts and rocketRender.ts in node (transpiled into node_modules/.cache, ignored by git).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import ts from 'typescript';

export const loadRocketModules = async () => {
const dir = path.resolve('node_modules/.cache/rocket-render', `${process.pid}.${Date.now()}.${Math.random().toString(36).slice(2)}`);
fs.mkdirSync(dir, { recursive: true });
for (const name of ['rocketSanitize', 'rocketRender']) {
let src = fs.readFileSync(path.resolve(`src/lib/utils/${name}.ts`), 'utf8');
src = src.replace("'./rocketSanitize'", "'./rocketSanitize.mjs'");
const { outputText } = ts.transpileModule(src, {
compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 }
});
fs.writeFileSync(path.join(dir, `${name}.mjs`), outputText);
}
try {
const sanitize = await import(pathToFileURL(path.join(dir, 'rocketSanitize.mjs')).href);
const render = await import(pathToFileURL(path.join(dir, 'rocketRender.mjs')).href);
return { sanitize, render };
} finally {
fs.rmSync(dir, { recursive: true, force: true });
}
};
