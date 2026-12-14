<script lang="ts">
	import { getContext } from 'svelte';
	import { orgBranding } from '#lib/stores/index.ts';
	import { GENERIC_LOGO_ALT, pickOrgLogo } from '#lib/utils/orgBranding.ts';

	interface Props {
		className?: string;
	}

	let { className = 'h-8 w-auto' }: Props = $props();

	// Both theme variants are rendered and switched by the `dark` class, so the
	// logo follows the active theme (and the forced-dark login) without JavaScript.
	const light = $derived(pickOrgLogo($orgBranding.logos, false));
	const dark = $derived(pickOrgLogo($orgBranding.logos, true));
	const i18n: any = getContext('i18n');
	const alt = $derived($orgBranding.displayName ?? $i18n.t(GENERIC_LOGO_ALT));
</script>

{#if light && dark}
	{#if light === dark}
		<img src={light} {alt} class={className} draggable="false" />
	{:else}
		<img src={light} {alt} class="{className} dark:hidden" draggable="false" />
		<img src={dark} {alt} class="{className} hidden dark:block" draggable="false" />
	{/if}
{/if}
