<script lang="ts">
	import katex from 'katex';
	import 'katex/contrib/mhchem';
	import 'katex/dist/katex.min.css';

	interface Props {
		content: string;
		displayMode?: boolean;
	}

	let { content, displayMode = false }: Props = $props();
</script>

<!-- eslint-disable-next-line svelte/no-at-html-tags -- KaTeX com trust:false, na lista de permitidos de html-sinks.test.mjs -->
{@html katex.renderToString(content, { displayMode, throwOnError: false, trust: false })}
