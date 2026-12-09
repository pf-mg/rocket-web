<script>
	import Spinner from './Spinner.svelte';


	/**
	 * @typedef {Object} Props
	 * @property {boolean} [show]
	 * @property {string} [content]
	 * @property {number} [opacity]
	 * @property {import('svelte').Snippet} [children]
	 */

	/** @type {Props} */
	let {
		show = false,
		content = '',
		opacity = 1,
		children
	} = $props();
</script>

<div class="relative">
	{#if show}
		<div class="absolute w-full h-full flex">
			<div
				class="absolute rounded-sm"
				style="inset: -10px; opacity: {opacity}; backdrop-filter: blur(5px);"
			></div>

			<div class="flex w-full flex-col justify-center">
				<div class=" py-3">
					<Spinner className="ml-2" />
				</div>

				{#if content !== ''}
					<div class="text-center text-gray-100 text-xs font-medium z-50">
						{content}
					</div>
				{/if}
			</div>
		</div>
	{/if}

	{@render children?.()}
</div>
