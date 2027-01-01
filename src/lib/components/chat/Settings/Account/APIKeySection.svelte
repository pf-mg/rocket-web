<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { effectiveLanguage } from '#lib/i18n/language.ts';
	import { toast } from 'svelte-sonner';
	import { onDestroy, onMount } from 'svelte';

	import {
		createAPIKey,
		deleteAPIKey,
		getAPIKey,
		type APIKeyInfo
	} from '#lib/apis/auths/index.ts';
	import { copyToClipboard } from '#lib/utils/index.ts';
	import Plus from '#lib/components/icons/Plus.svelte';
	import Modal from '#lib/components/common/Modal.svelte';
	import ConfirmDialog from '#lib/components/common/ConfirmDialog.svelte';

	const i18n = getI18n();

	// Hint and metadata of the current key. The server does not keep the full key.
	let info: APIKeyInfo | null = $state(null);
	let loaded = $state(false);
	let busy = $state(false);

	// The full key lives here only between the creation answer and the closing of the dialog.
	let newKey = $state('');
	let newKeyCopied = $state(false);

	let showRegenerateConfirm = $state(false);
	let showDeleteConfirm = $state(false);

	const clearNewKey = () => {
		newKey = '';
		newKeyCopied = false;
	};

	const formatTime = (seconds: number | null | undefined) =>
		seconds ? new Date(seconds * 1000).toLocaleString($effectiveLanguage) : $i18n.t('Never');

	const createHandler = async (regenerating: boolean) => {
		busy = true;
		try {
			const { api_key, ...metadata } = await createAPIKey(localStorage.token);
			info = metadata;
			newKey = api_key;
			toast.success(regenerating ? $i18n.t('API Key regenerated.') : $i18n.t('API Key created.'));
		} catch (error) {
			toast.error(`${error}` || $i18n.t('Failed to create API Key.'));
		} finally {
			busy = false;
		}
	};

	const deleteHandler = async () => {
		busy = true;
		try {
			await deleteAPIKey(localStorage.token);
			info = null;
			clearNewKey();
			toast.success($i18n.t('API Key deleted.'));
		} catch (error) {
			toast.error(`${error}` || $i18n.t('Failed to delete API Key.'));
		} finally {
			busy = false;
		}
	};

	onMount(async () => {
		info = await getAPIKey(localStorage.token).catch((error) => {
			console.log(error);
			return null;
		});
		loaded = true;
	});

	// Leaving the screen drops the key from the page state.
	onDestroy(clearNewKey);
</script>

<div class="justify-between w-full">
	<div class="flex justify-between w-full">
		<div class="self-center text-xs font-medium">{$i18n.t('API Key')}</div>
	</div>

	<div class="flex flex-col mt-2 gap-2">
		{#if info}
			<div class="text-xs flex flex-col gap-1" data-testid="api-key-info">
				<div class="flex justify-between gap-2">
					<span class="text-gray-500">{$i18n.t('API Key')}</span>
					<span class="font-mono" data-testid="api-key-hint">{info.api_key_hint}</span>
				</div>
				<div class="flex justify-between gap-2">
					<span class="text-gray-500">{$i18n.t('Created')}</span>
					<span>{formatTime(info.created_at)}</span>
				</div>
				<div class="flex justify-between gap-2">
					<span class="text-gray-500">{$i18n.t('Expires')}</span>
					<span>{formatTime(info.expires_at)}</span>
				</div>
				<div class="flex justify-between gap-2">
					<span class="text-gray-500">{$i18n.t('Last used')}</span>
					<span>{formatTime(info.last_used_at)}</span>
				</div>
			</div>

			<div class="flex gap-1.5">
				<button
					type="button"
					class="px-3 py-1 text-xs font-medium rounded-lg bg-gray-100/70 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 transition"
					disabled={busy}
					onclick={() => {
						showRegenerateConfirm = true;
					}}
				>
					{$i18n.t('Regenerate')}
				</button>
				<button
					type="button"
					class="px-3 py-1 text-xs font-medium rounded-lg text-red-600 bg-gray-100/70 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 transition"
					disabled={busy}
					onclick={() => {
						showDeleteConfirm = true;
					}}
				>
					{$i18n.t('Delete')}
				</button>
			</div>
		{:else if loaded}
			<div>
				<button
					type="button"
					class="flex gap-1.5 items-center font-medium px-3.5 py-1.5 rounded-lg bg-gray-100/70 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-850 transition"
					disabled={busy}
					onclick={() => {
						createHandler(false);
					}}
				>
					<Plus strokeWidth="2" className=" size-3.5" />

					{$i18n.t('Create new secret key')}
				</button>
			</div>
		{/if}
	</div>
</div>

<!-- Escape or a click outside also close the dialog and clear the key. -->
<Modal
	size="sm"
	bind:show={
		() => newKey !== '',
		(open) => {
			if (!open) clearNewKey();
		}
	}
>
	<div class="px-5 py-4 flex flex-col gap-3" role="dialog" aria-modal="true" data-testid="api-key-dialog">
		<div class="text-lg font-semibold dark:text-gray-200">{$i18n.t('Save your API key')}</div>

		<div class="text-sm text-gray-500" data-testid="api-key-warning">
			{$i18n.t('This key is shown only now and cannot be shown again. Copy it and store it somewhere safe.')}
		</div>

		<div class="flex">
			<input
				class="w-full text-sm font-mono py-1 px-2 rounded-lg dark:text-gray-300 dark:bg-gray-850 outline-hidden"
				type="text"
				readonly
				value={newKey}
				data-testid="api-key-full"
			/>

			<button
				type="button"
				class="ml-1.5 px-3 py-1 text-xs font-medium dark:hover:bg-gray-850 transition rounded-lg"
				onclick={() => {
					copyToClipboard(newKey);
					newKeyCopied = true;
				}}
			>
				{newKeyCopied ? $i18n.t('Copied') : $i18n.t('Copy')}
			</button>
		</div>

		<div class="flex justify-end">
			<button
				type="button"
				class="px-3.5 py-1.5 text-sm font-medium bg-black hover:bg-gray-900 text-white dark:bg-white dark:text-black dark:hover:bg-gray-100 transition rounded-full"
				onclick={clearNewKey}
			>
				{$i18n.t('Close')}
			</button>
		</div>
	</div>
</Modal>

<ConfirmDialog
	bind:show={showRegenerateConfirm}
	title={$i18n.t('Regenerate API key?')}
	message={$i18n.t('The current key stops working immediately. Anything that uses it will fail until you switch to the new key.')}
	confirmLabel={$i18n.t('Regenerate')}
	onConfirm={() => createHandler(true)}
/>

<ConfirmDialog
	bind:show={showDeleteConfirm}
	title={$i18n.t('Delete API key?')}
	message={$i18n.t('The current key stops working immediately. Anything that uses it will fail.')}
	confirmLabel={$i18n.t('Delete')}
	onConfirm={deleteHandler}
/>
