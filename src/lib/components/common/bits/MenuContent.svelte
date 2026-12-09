<script lang="ts">
	import { DropdownMenu } from 'bits-ui';
	import { getContext } from 'svelte';

	import { flyAndScale } from '#lib/utils/transitions/index.ts';

	let {
		children,
		class: className = '',
		transition = flyAndScale,
		...rest
	}: Record<string, any> = $props();

	const menu = getContext<{ closeFocus: boolean } | undefined>('rocket-menu');
</script>

<DropdownMenu.Content
	forceMount
	class={className}
	onCloseAutoFocus={(e: Event) => {
		if (menu && menu.closeFocus === false) e.preventDefault();
	}}
	{...rest}
>
	{#snippet child({ wrapperProps, props, open }: any)}
		{#if open}
			<div {...wrapperProps}>
				<div {...props} transition:transition>
					{@render children?.()}
				</div>
			</div>
		{/if}
	{/snippet}
</DropdownMenu.Content>
