<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { onMount, getContext } from 'svelte';
	import Message from './Message.svelte';

	const i18n = getI18n();

	let { messages = $bindable([]) } = $props();
</script>

<div class="py-3 space-y-3">
	{#each messages as message, idx}
		<Message
			bind:message={messages[idx]}
			{idx}
			onDelete={() => {
				messages = messages.filter((message, messageIdx) => messageIdx !== idx);
			}}
		/>
	{/each}
</div>
