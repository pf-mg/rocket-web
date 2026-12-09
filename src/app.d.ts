// See https://svelte.dev/docs/kit/types#app for information about these interfaces
declare global {
	namespace App {
		// interface Error {}
		// interface Locals {}
		// interface PageData {}
		// interface Platform {}
	}

	// Constants injected by vite `define` (vite.config.ts)
	const APP_VERSION: string;
	const APP_BASE_VERSION: string;
	const APP_BUILD_HASH: string;

	// Google Identity / Picker scripts loaded at runtime
	const google: any;
	const gapi: any;
}

declare module 'file-saver';
declare module 'sortablejs';

export {};
