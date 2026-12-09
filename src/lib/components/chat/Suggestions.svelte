<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import Fuse from 'fuse.js';
	import Bolt from '#lib/components/icons/Bolt.svelte';
	import { onMount, getContext, untrack } from 'svelte';
	import { WEBUI_NAME } from '#lib/stores/index.ts';
	import { WEBUI_VERSION } from '#lib/constants.ts';

	const i18n = getI18n();
	interface Props {
		onselect?: (content: string) => void;
		suggestionPrompts?: any;
		className?: string;
		inputValue?: string;
	}

	let { suggestionPrompts = [], className = '', inputValue = '', onselect = () => {} }: Props = $props();

	let sortedPrompts = $state.raw<any[]>([]);

	const fuseOptions = {
		keys: ['content', 'title'],
		threshold: 0.5
	};

	let fuse = $derived(new Fuse(sortedPrompts, fuseOptions));
	let filteredPrompts = $state.raw<any[]>([]);



	// Helper function to check if arrays are the same
	// (based on unique IDs oder content)
	function arraysEqual(a: any, b: any) {
		if (a.length !== b.length) return false;
		for (let i = 0; i < a.length; i++) {
			if ((a[i].id ?? a[i].content) !== (b[i].id ?? b[i].content)) {
				return false;
			}
		}
		return true;
	}

	const getFilteredPrompts = (inputValue: any) => {
		if (inputValue.length > 500) {
			filteredPrompts = [];
		} else {
			const newFilteredPrompts =
				inputValue.trim() && fuse
					? fuse.search(inputValue.trim()).map((result) => result.item)
					: sortedPrompts;

			// Compare with the oldFilteredPrompts
			// If there's a difference, update array + version
			if (!arraysEqual(filteredPrompts, newFilteredPrompts)) {
				filteredPrompts = newFilteredPrompts;
			}
		}
	};

	$effect.pre(() => {
		if (suggestionPrompts) {
			const sp = suggestionPrompts;
			const iv = inputValue;
			untrack(() => {
				sortedPrompts = [...(sp ?? [])].sort(() => Math.random() - 0.5);
				getFilteredPrompts(iv);
			});
		}
	});
	// Initialize Fuse
	
	// Update the filteredPrompts if inputValue changes
	// Only increase version if something wirklich geändert hat
	$effect.pre(() => {
		const iv = inputValue;
		untrack(() => getFilteredPrompts(iv));
	});
</script>

<div class="mb-1 flex gap-1 text-xs font-medium items-center text-gray-400 dark:text-gray-600">
	{#if filteredPrompts.length > 0}
		<Bolt />
		{$i18n.t('Suggested')}
	{:else}
		<!-- Keine Vorschläge -->

		<div
			class="flex w-full text-center items-center justify-center self-start text-gray-400 dark:text-gray-600"
		>
			{$WEBUI_NAME} ‧ v{WEBUI_VERSION}
		</div>
	{/if}
</div>

<div class="h-40 overflow-auto scrollbar-none {className} items-start">
	{#if filteredPrompts.length > 0}
		{#each filteredPrompts as prompt, idx (prompt.id || prompt.content)}
			<button
				class="waterfall flex flex-col flex-1 shrink-0 w-full justify-between
				       px-3 py-2 rounded-xl bg-transparent hover:bg-black/5
				       dark:hover:bg-white/5 transition group"
				style="animation-delay: {idx * 60}ms"
				onclick={() => onselect(prompt.content)}
			>
				<div class="flex flex-col text-left">
					{#if prompt.title && prompt.title[0] !== ''}
						<div
							class="font-medium dark:text-gray-300 dark:group-hover:text-gray-200 transition line-clamp-1"
						>
							{prompt.title[0]}
						</div>
						<div class="text-xs text-gray-500 font-normal line-clamp-1">
							{prompt.title[1]}
						</div>
					{:else}
						<div
							class="font-medium dark:text-gray-300 dark:group-hover:text-gray-200 transition line-clamp-1"
						>
							{prompt.content}
						</div>
						<div class="text-xs text-gray-500 font-normal line-clamp-1">{$i18n.t('Prompt')}</div>
					{/if}
				</div>
			</button>
		{/each}
	{/if}
</div>

<style>
	/* Waterfall animation for the suggestions */
	@keyframes fadeInUp {
		0% {
			opacity: 0;
			transform: translateY(20px);
		}
		100% {
			opacity: 1;
			transform: translateY(0);
		}
	}

	.waterfall {
		opacity: 0;
		animation-name: fadeInUp;
		animation-duration: 200ms;
		animation-fill-mode: forwards;
		animation-timing-function: ease;
	}
</style>
