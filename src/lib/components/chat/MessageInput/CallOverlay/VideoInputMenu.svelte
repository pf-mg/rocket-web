<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { DropdownMenu } from '#lib/components/common/bits/index.ts';
	import { flyAndScale } from '#lib/utils/transitions/index.ts';
	import { getContext } from 'svelte';

	const i18n = getI18n();
	import Dropdown from '#lib/components/common/Dropdown.svelte';

	interface Props {
		onchange?: (deviceId: string) => void;
		onClose?: Function;
		devices: any;
		children?: import('svelte').Snippet;
	}

	let { onClose = () => {}, devices, children, onchange = () => {} }: Props = $props();

	let show = $state(false);
</script>

<Dropdown
	bind:show
	onchange={(e) => {
		if (e === false) {
			onClose();
		}
	}}
>
	{@render children?.()}

	{#snippet content()}
		<div >
			<DropdownMenu.Content
				class="w-full max-w-[180px] rounded-lg px-1 py-1.5 border border-gray-300/30 dark:border-gray-700/50 z-9999 bg-white dark:bg-gray-900 dark:text-white shadow-xs"
				sideOffset={6}
				side="top"
				align="start"
				transition={flyAndScale}
			>
				{#each devices as device}
					<DropdownMenu.Item
						class="flex gap-2 items-center px-3 py-2 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
						onclick={() => {
							onchange(device.deviceId);
						}}
					>
						<div class="flex items-center">
							<div class=" line-clamp-1">
								{device?.label ?? 'Camera'}
							</div>
						</div>
					</DropdownMenu.Item>
				{/each}
			</DropdownMenu.Content>
		</div>
	{/snippet}
</Dropdown>
