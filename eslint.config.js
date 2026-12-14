import js from '@eslint/js';
import ts from 'typescript-eslint';
import svelte from 'eslint-plugin-svelte';
import prettier from 'eslint-config-prettier';
import globals from 'globals';

export default ts.config(
	{
		ignores: [
			'node_modules/',
			'build/',
			'.svelte-kit/',
			'package/',
			'.audit-reports/',
			'.venv/',
			'venv/',
			'.pytest_cache/',
			'.hypothesis/',
			'backend/',
			'static/',
			'cypress/',
			'org-branding/',
			'tests/fixtures/'
		]
	},
	js.configs.recommended,
	...ts.configs.recommended,
	...svelte.configs['flat/recommended'],
	prettier,
	...svelte.configs['flat/prettier'],
	{
		languageOptions: {
			globals: { ...globals.browser, ...globals.node }
		},
		rules: {
			// Downgraded to warnings during the Svelte 5 migration (upstream code still triggers them).
			'@typescript-eslint/no-explicit-any': 'warn',
			'@typescript-eslint/no-unused-vars': [
				'warn',
				{ argsIgnorePattern: '^_', varsIgnorePattern: '^_' }
			],
			'@typescript-eslint/no-unsafe-function-type': 'warn',
			'svelte/require-each-key': 'warn',
			'svelte/no-navigation-without-resolve': 'warn',
			'svelte/no-useless-mustaches': 'warn',
			'prefer-const': 'warn',
			'no-useless-assignment': 'warn',
			'no-useless-escape': 'warn',
			'no-empty': ['warn', { allowEmptyCatch: true }],
			'no-extra-boolean-cast': 'warn',
			'preserve-caught-error': 'warn',
			'@typescript-eslint/no-unused-expressions': [
				'warn',
				{ allowShortCircuit: true, allowTernary: true }
			],
			'svelte/no-unused-svelte-ignore': 'warn',
			'svelte/prefer-svelte-reactivity': 'warn',
			'svelte/prefer-writable-derived': 'warn'
		}
	},
	{
		// Sanitizers remove control characters on purpose.
		files: [
			'src/lib/utils/index.ts',
			'src/lib/utils/rocketRender.ts',
			'src/lib/utils/rocketSanitize.ts',
			'tests/frontend/**'
		],
		rules: { 'no-control-regex': 'off' }
	},
	{
		files: ['**/*.svelte', '**/*.svelte.ts', '**/*.svelte.js'],
		languageOptions: {
			parserOptions: { parser: ts.parser, extraFileExtensions: ['.svelte'] }
		}
	}
);
