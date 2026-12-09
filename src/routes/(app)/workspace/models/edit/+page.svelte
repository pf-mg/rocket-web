<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { toast } from 'svelte-sonner';
	import { goto } from '$app/navigation';

	import { onMount, getContext } from 'svelte';
	const i18n = getI18n();

	import { page } from '$app/state';
	import { config, models, settings } from '#lib/stores/index.ts';

	import { getModelById, updateModelById } from '#lib/apis/models/index.ts';

	import { getModels } from '#lib/apis/index.ts';
	import ModelEditor from '#lib/components/workspace/Models/ModelEditor.svelte';

	let model = $state<any>(null);

	onMount(async () => {
		const _id = page.url.searchParams.get('id');
		if (_id) {
			model = await getModelById(localStorage.token, _id).catch((e) => {
				return null;
			});

			if (!model) {
				goto('/workspace/models');
			}
		} else {
			goto('/workspace/models');
		}
	});

	const onSubmit = async (modelInfo: any) => {
		const res = await updateModelById(localStorage.token, modelInfo.id, modelInfo);

		if (res) {
			await models.set(await getModels(localStorage.token));
			toast.success($i18n.t('Model updated successfully'));
			await goto('/workspace/models');
		}
	};
</script>

{#if model}
	<ModelEditor edit={true} {model} {onSubmit} />
{/if}
