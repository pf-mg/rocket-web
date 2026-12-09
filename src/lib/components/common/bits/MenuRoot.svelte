<script lang="ts">
	import { DropdownMenu } from 'bits-ui';
	import { setContext } from 'svelte';

	// `typeahead` is accepted for compatibility but bits-ui 2 has no such option.
	let {
		open = $bindable(false),
		onOpenChange,
		closeFocus = true,
		typeahead = undefined,
		children,
		...rest
	}: Record<string, any> = $props();

	setContext('rocket-menu', {
		get closeFocus() {
			return closeFocus;
		}
	});
</script>

<DropdownMenu.Root bind:open {onOpenChange} {...rest}>
	{@render children?.()}
</DropdownMenu.Root>
