<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import MarkdownInlineTokens from './MarkdownInlineTokens.svelte';
	import { sanitizeHtml } from '#lib/utils/rocketSanitize.ts';
	import { renderHtmlToken, safeLinkHref, embedSandbox } from '#lib/utils/rocketRender.ts';
	import { toast } from 'svelte-sonner';

	import type { Token } from 'marked';
	import { getContext } from 'svelte';

	const i18n = getI18n();

	import { WEBUI_BASE_URL } from '#lib/constants.ts';
	import { copyToClipboard, unescapeHtml } from '#lib/utils/index.ts';

	import Image from '#lib/components/common/Image.svelte';
	import KatexRenderer from './KatexRenderer.svelte';
	import Source from './Source.svelte';

	interface Props {
		id: string;
		tokens: any[];
		onSourceClick?: Function;
	}

	let { id, tokens, onSourceClick = () => {} }: Props = $props();
</script>

{#each tokens as token}
	{#if token.type === 'escape'}
		{unescapeHtml(token.text)}
	{:else if token.type === 'html'}
		{@const rendered = renderHtmlToken(token.text, true)}
		{#if rendered.kind === 'html'}
			<!-- eslint-disable-next-line svelte/no-at-html-tags -- output goes through sanitizeHtml -->
			{@html sanitizeHtml(rendered.html)}
		{:else if rendered.kind === 'source'}
			<Source {id} {token} onClick={onSourceClick} />
		{/if}
	{:else if token.type === 'link'}
		{@const href = safeLinkHref(token.href)}
		{#if !href}
			{#if token.tokens}
				<MarkdownInlineTokens id={`${id}-a`} tokens={token.tokens} {onSourceClick} />
			{:else}
				{token.text}
			{/if}
		{:else if token.tokens}
			<a {href} target="_blank" rel="nofollow noopener noreferrer" title={token.title}>
				<MarkdownInlineTokens id={`${id}-a`} tokens={token.tokens} {onSourceClick} />
			</a>
		{:else}
			<a {href} target="_blank" rel="nofollow noopener noreferrer" title={token.title}
				>{token.text}</a
			>
		{/if}
	{:else if token.type === 'image'}
		{@const src = safeLinkHref(token.href)}
		{#if src}
			<Image {src} alt={token.text} />
		{:else}
			{token.text}
		{/if}
	{:else if token.type === 'strong'}
		<strong><MarkdownInlineTokens id={`${id}-strong`} tokens={token.tokens} {onSourceClick} /></strong>
	{:else if token.type === 'em'}
		<em><MarkdownInlineTokens id={`${id}-em`} tokens={token.tokens} {onSourceClick} /></em>
	{:else if token.type === 'codespan'}
		<!-- svelte-ignore a11y_click_events_have_key_events -->
		<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
		<code
			class="codespan cursor-pointer"
			onclick={() => {
				copyToClipboard(unescapeHtml(token.text));
				toast.success($i18n.t('Copied to clipboard'));
			}}>{unescapeHtml(token.text)}</code
		>
	{:else if token.type === 'br'}
		<br />
	{:else if token.type === 'del'}
		<del><MarkdownInlineTokens id={`${id}-del`} tokens={token.tokens} {onSourceClick} /></del>
	{:else if token.type === 'inlineKatex'}
		{#if token.text}
			<KatexRenderer content={token.text} displayMode={false} />
		{/if}
	{:else if token.type === 'iframe'}
		<iframe
			src="{WEBUI_BASE_URL}/api/v1/files/{encodeURIComponent(token.fileId)}/content"
			title={token.fileId}
			width="100%"
			height="400"
			frameborder="0"
			sandbox={embedSandbox()}
		></iframe>
	{:else if token.type === 'text'}
		{token.raw}
	{/if}
{/each}
