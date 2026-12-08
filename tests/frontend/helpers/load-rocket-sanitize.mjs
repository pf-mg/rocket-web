// Loads src/lib/utils/rocketSanitize.ts in node by transpiling it on the fly with the
// `typescript` devDependency. The output goes to node_modules/.cache (ignored by git), so
// there is no generated duplicate in the source tree that could drift from the .ts file.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import ts from 'typescript';

export const loadRocketSanitize = async () => {
const src = fs.readFileSync(path.resolve('src/lib/utils/rocketSanitize.ts'), 'utf8');
const { outputText } = ts.transpileModule(src, {
compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 }
});
const dir = path.resolve('node_modules/.cache/rocket-sanitize');
fs.mkdirSync(dir, { recursive: true });
const file = path.join(dir, `rocketSanitize.${process.pid}.${Date.now()}.mjs`);
fs.writeFileSync(file, outputText);
try {
return await import(pathToFileURL(file).href);
} finally {
fs.rmSync(file, { force: true });
}
};
