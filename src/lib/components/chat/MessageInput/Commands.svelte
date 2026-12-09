<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { toast } from 'svelte-sonner';

	import { knowledge, prompts } from '#lib/stores/index.ts';

	import { removeLastWordFromString } from '#lib/utils/index.ts';
	import { getPrompts } from '#lib/apis/prompts/index.ts';
	import { getKnowledgeBases } from '#lib/apis/knowledge/index.ts';

	import Prompts from './Commands/Prompts.svelte';
	import Knowledge from './Commands/Knowledge.svelte';
	import Models from './Commands/Models.svelte';
	import Spinner from '#lib/components/common/Spinner.svelte';

	/**
	 * @typedef {Object} Props
	 * @property {string} [prompt]
	 * @property {any} [files]
	 * @property {(detail: any) => void} [onupload]
	 * @property {(detail?: any) => void} [onselect]
	 */

	/** @type {Props} */
	let {
		prompt = $bindable(''),
		files = $bindable([]),
		onupload = () => {},
		onselect = () => {}
	} = $props();

	let loading = $state(false);
	let commandElement = $state<any>(null);

	export const selectUp = () => {
		commandElement?.selectUp();
	};

	export const selectDown = () => {
		commandElement?.selectDown();
	};



	const init = async () => {
		loading = true;
		await Promise.all([
			(async () => {
				prompts.set(await getPrompts(localStorage.token));
			})(),
			(async () => {
				knowledge.set(await getKnowledgeBases(localStorage.token));
			})()
		]);
		loading = false;
	};
	const command = $derived(prompt?.split('\n').pop()?.split(' ')?.pop() ?? '');
	const show = $derived(
		['/', '#', '@'].includes(command?.charAt(0)) || '\\#' === command.slice(0, 2)
	);

	$effect.pre(() => {
		if (show) {
			untrack(() => init());
		}
	});
</script>

{#if show}
	{#if !loading}
		{#if command?.charAt(0) === '/'}
			<Prompts bind:this={commandElement} bind:prompt bind:files {command} />
		{:else if (command?.charAt(0) === '#' && command.startsWith('#') && !command.includes('# ')) || ('\\#' === command.slice(0, 2) && command.startsWith('#') && !command.includes('# '))}
			<Knowledge
				bind:this={commandElement}
				bind:prompt
				command={command.includes('\\#') ? command.slice(2) : command}
				onyoutube={(detail) => {
					console.log(detail);
					onupload({
						type: 'youtube',
						data: detail
					});
				}}
				onurl={(detail) => {
					console.log(detail);
					onupload({
						type: 'web',
						data: detail
					});
				}}
				onselect={(detail) => {
					console.log(detail);
					if (files.find((f: any) => f.id === detail.id)) {
						return;
					}

					files = [
						...files,
						{
							...detail,
							status: 'processed'
						}
					];

					onselect();
				}}
			/>
		{:else if command?.charAt(0) === '@'}
			<Models
				bind:this={commandElement}
				{command}
				onselect={(detail) => {
					prompt = removeLastWordFromString(prompt, command);
					onselect({
						type: 'model',
						data: detail
					});
				}}
			/>
		{/if}
	{:else}
		<div
			id="commands-container"
			class="px-2 mb-2 text-left w-full absolute bottom-0 left-0 right-0 z-10"
		>
			<div class="flex w-full rounded-xl border border-gray-100 dark:border-gray-850">
				<div
					class="max-h-60 flex flex-col w-full rounded-xl bg-white dark:bg-gray-900 dark:text-gray-100"
				>
					<Spinner />
				</div>
			</div>
		</div>
	{/if}
{/if}
