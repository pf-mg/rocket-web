<script>
	/**
	 * @typedef {Object} Props
	 * @property {import('svelte').Snippet} [children]
	 */

	/** @type {Props} */
	let { children } = $props();
</script>

<div class=" self-center font-semibold line-clamp-1 flex gap-1 items-center">
	{@render children?.()}
</div>
