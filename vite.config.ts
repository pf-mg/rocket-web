import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

import { viteStaticCopy } from 'vite-plugin-static-copy';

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
		sveltekit(),
		viteStaticCopy({
			targets: [
				{
					src: 'node_modules/onnxruntime-web/dist/*.jsep.*',

					dest: 'wasm'
				}
			]
		})
	],
	define: {
		APP_VERSION: JSON.stringify(process.env.npm_package_version),
		APP_BUILD_HASH: JSON.stringify(process.env.APP_BUILD_HASH || 'dev-build')
	},
build: {
sourcemap: true
},
// Rocket: dev server (hot reload). Backend routes go to the running backend;
// polling makes file changes on Windows bind mounts visible inside Docker.
server: {
host: '0.0.0.0',
port: 5173,
strictPort: true,
		// The browser reaches the dev server on the published host port.
		hmr: { clientPort: Number(process.env.ROCKET_WEB_DEV_PORT) || undefined },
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
