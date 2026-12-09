<script lang="ts">
	import type { Tag } from '#lib/types/index.ts';
	import {
		addTagById,
		deleteTagById,
		getAllTags,
		getChatList,
		getChatListByTagName,
		getTagsById,
		updateChatById
	} from '#lib/apis/chats/index.ts';
	import {
		tags as _tags,
		chats,
		pinnedChats,
		currentChatPage,
		scrollPaginationEnabled
	} from '#lib/stores/index.ts';
	import { onMount } from 'svelte';

	import Tags from '../common/Tags.svelte';
	import { toast } from 'svelte-sonner';

	/**
	 * @typedef {Object} Props
	 * @property {string} [chatId]
	 * @property {(detail: { name: string }) => void} [onadd]
	 * @property {(detail: { name: string }) => void} [ondelete]
	 */

	/** @type {any} */
	let { chatId = '', onadd, ondelete }: any = $props();
	let tags = $state<Tag[]>([]);

	const getTags = async () => {
		return await getTagsById(localStorage.token, chatId).catch(async (error) => {
			return [];
		});
	};

	const addTag = async (tagName: any) => {
		const res = await addTagById(localStorage.token, chatId, tagName).catch(async (error) => {
			toast.error(`${error}`);
			return null;
		});
		if (!res) {
			return;
		}

		tags = await getTags();
		await updateChatById(localStorage.token, chatId, {
			tags: tags
		});

		await _tags.set(await getAllTags(localStorage.token));
		onadd?.({
			name: tagName
		});
	};

	const deleteTag = async (tagName: any) => {
		const res = await deleteTagById(localStorage.token, chatId, tagName);
		tags = await getTags();
		await updateChatById(localStorage.token, chatId, {
			tags: tags
		});

		await _tags.set(await getAllTags(localStorage.token));
		ondelete?.({
			name: tagName
		});
	};

	onMount(async () => {
		if (chatId) {
			tags = await getTags();
		}
	});
</script>

<Tags
	{tags}
	ondelete={(e: any) => {
		deleteTag(e);
	}}
	onadd={(e: any) => {
		addTag(e);
	}}
/>
