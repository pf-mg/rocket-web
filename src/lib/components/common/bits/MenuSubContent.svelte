<script lang="ts">
	import { DropdownMenu } from 'bits-ui';

	import { flyAndScale } from '#lib/utils/transitions/index.ts';

	let {
		children,
		class: className = '',
		transition = flyAndScale,
		...rest
	}: Record<string, any> = $props();
</script>

<DropdownMenu.SubContent forceMount class={className} {...rest}>
	{#snippet child({ wrapperProps, props, open }: any)}
		{#if open}
			<div {...wrapperProps}>
				<div {...props} transition:transition>
					{@render children?.()}
				</div>
			</div>
		{/if}
	{/snippet}
</DropdownMenu.SubContent>
