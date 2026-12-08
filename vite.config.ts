import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';
import { readFileSync } from 'node:fs';

// Rocket: the Open WebUI release the fork is based on comes from package.json.
const rocketBaseVersion = JSON.parse(readFileSync('./package.json', 'utf-8')).rocketWeb?.baseVersion;


// /** @type {import('vite').Plugin} */
// const viteServerConfig = {
// 	name: 'log-request-middleware',
// 	configureServer(server) {
// 		server.middlewares.use((req, res, next) => {
// 			res.setHeader('Access-Control-Allow-Origin', '*');
// 			res.setHeader('Access-Control-Allow-Methods', 'GET');
// 			res.setHeader('Cross-Origin-Opener-Policy', 'same-origin');
// 			res.setHeader('Cross-Origin-Embedder-Policy', 'require-corp');
// 			next();
// 		});
// 	}
// };

export default defineConfig({
	plugins: [
		sveltekit()
	],
	define: {
		APP_VERSION: JSON.stringify(process.env.npm_package_version),
		APP_BASE_VERSION: JSON.stringify(rocketBaseVersion),
		APP_BUILD_HASH: JSON.stringify(process.env.APP_BUILD_HASH || 'dev-build')
	},
build: {
sourcemap: true
},
// Rocket: dev server with hot reload (scripts/dev.ps1). Backend routes go to the
// backend running on the host (ROCKET_WEB_BACKEND_URL).
server: {
host: '127.0.0.1',
port: Number(process.env.ROCKET_WEB_PORT) || 17100,
strictPort: true,
watch: { usePolling: process.env.CHOKIDAR_USEPOLLING === 'true', interval: 300 },
proxy: Object.fromEntries(
['/api', '/oauth', '/ollama', '/openai', '/health', '/manifest.json', '/opensearch.xml', '/cache', '/ws'].map(
(path) => [
path,
{ target: process.env.ROCKET_WEB_BACKEND_URL || 'http://localhost:8080', ws: path === '/ws' }
]
)
)
},
	worker: {
		format: 'es'
	}
});
