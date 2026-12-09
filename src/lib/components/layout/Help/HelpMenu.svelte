<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { DropdownMenu } from '#lib/components/common/bits/index.ts';
	import { getContext } from 'svelte';

	import { showSettings } from '#lib/stores/index.ts';
	import { flyAndScale } from '#lib/utils/transitions/index.ts';

	import Dropdown from '#lib/components/common/Dropdown.svelte';
	import QuestionMarkCircle from '#lib/components/icons/QuestionMarkCircle.svelte';
	import Lifebuoy from '#lib/components/icons/Lifebuoy.svelte';
	import Keyboard from '#lib/components/icons/Keyboard.svelte';
	const i18n = getI18n();


	interface Props {
		showDocsHandler: Function;
		showShortcutsHandler: Function;
		onClose?: Function;
		children?: import('svelte').Snippet;
	}

	let {
		showDocsHandler,
		showShortcutsHandler,
		onClose = () => {},
		children
	}: Props = $props();
</script>

<Dropdown
	onchange={(e) => {
		if (e === false) {
			onClose();
		}
	}}
>
	{@render children?.()}

	{#snippet content()}
		<div>
			<DropdownMenu.Content
				class="w-full max-w-[200px] rounded-xl px-1 py-1.5 border border-gray-300/30 dark:border-gray-700/50 z-50 bg-white dark:bg-gray-850 dark:text-white shadow-lg"
				sideOffset={4}
				side="top"
				align="end"
				transition={flyAndScale}
			>
				<DropdownMenu.Item
					class="flex gap-2 items-center px-3 py-2 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					id="chat-share-button"
					onclick={() => {
						window.open('https://docs.openwebui.com', '_blank');
					}}
				>
					<QuestionMarkCircle className="size-5" />
					<div class="flex items-center">{$i18n.t('Documentation')}</div>
				</DropdownMenu.Item>

				<DropdownMenu.Item
					class="flex gap-2 items-center px-3 py-2 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					id="chat-share-button"
					onclick={() => {
						showShortcutsHandler();
					}}
				>
					<Keyboard className="size-5" />
					<div class="flex items-center">{$i18n.t('Keyboard shortcuts')}</div>
				</DropdownMenu.Item>
			</DropdownMenu.Content>
		</div>
	{/snippet}
</Dropdown>
