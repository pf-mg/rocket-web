<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import TagInput from './Tags/TagInput.svelte';
	import TagList from './Tags/TagList.svelte';
	import { getContext } from 'svelte';

	const i18n = getI18n();

	let {
		tags = $bindable([]),
		ondelete = (name: string) => {},
		onadd = (name: string) => {}
	} = $props();
</script>

<div class="flex flex-row flex-wrap gap-1 line-clamp-1">
	<TagList
		{tags}
		ondelete={(name: any) => {
			ondelete(name);
		}}
	/>

	<TagInput
		label={tags.length == 0 ? $i18n.t('Add Tags') : ''}
		onadd={(name) => {
			onadd(name);
		}}
	/>
</div>
