<script lang="ts">
	import { modelLabel } from '#lib/utils/modelLabel.ts';
	import { marked } from 'marked';
	import { replaceTokens, processResponseContent } from '#lib/utils/index.ts';
	import { user } from '#lib/stores/index.ts';

	import markedExtension from '#lib/utils/marked/extension.ts';
	import markedKatexExtension from '#lib/utils/marked/katex-extension.ts';

	import MarkdownTokens from './Markdown/MarkdownTokens.svelte';



	/**
	 * @typedef {Object} Props
	 * @property {string} [id]
	 * @property {any} content
	 * @property {any} [model]
	 * @property {boolean} [save]
	 * @property {any} [sourceIds]
	 * @property {any} [onSourceClick]
	 * @property {any} [onTaskClick]
	 * @property {(value: any) => void} [oncode]
	 * @property {(detail: any) => void} [onupdate]
	 */

	/** @type {Props} */
	let {
		id = '',
		content,
		model = null,
		save = false,
		sourceIds = [],
		onSourceClick = () => {},
		onTaskClick = () => {},
		oncode = () => {},
		onupdate = () => {}
	}: any = $props();

	let tokens = $state<any[]>([]);

	const options = {
		throwOnError: false
	};

	marked.use(markedKatexExtension(options));
	marked.use(markedExtension(options));

	$effect.pre(() => {
		(async () => {
			if (content) {
				tokens = marked.lexer(
					replaceTokens(processResponseContent(content), sourceIds, model ? modelLabel(model) : undefined, $user?.name)
				);
			}
		})();
	});
</script>

{#key id}
	<MarkdownTokens
		{tokens}
		{id}
		{save}
		{onTaskClick}
		{onSourceClick}
		{onupdate}
		{oncode}
	/>
{/key}
