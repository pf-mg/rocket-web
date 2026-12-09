<script lang="ts">
	import { orgBranding } from '#lib/stores/index.ts';
	import { brandTitle } from '#lib/utils/orgBranding.ts';
	import OrgLogo from '#lib/components/common/OrgLogo.svelte';

	// Rocket: organization identity next to the Rocket one. Absent when no branding.
	const hasLogo = $derived(
		Boolean($orgBranding.logos.light || $orgBranding.logos.dark)
	);
</script>

{#if hasLogo || $orgBranding.displayName}
	<div
		id="org-brand-bar"
		class="px-3 pt-2 pb-1 flex items-center gap-2 min-w-0 text-gray-700 dark:text-gray-300"
	>
		<OrgLogo className="h-6 w-auto max-w-[96px] object-contain shrink-0" />
		{#if $orgBranding.displayName}
			<span class="text-xs font-medium truncate">{brandTitle($orgBranding.displayName)}</span>
		{/if}
	</div>
{/if}
