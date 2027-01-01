<script lang="ts">
	import { languageOption } from '#lib/i18n/language.ts';

	interface Props {
		/** Supported language tag: en-US, pt-BR, es-ES or zh-CN. */
		code: string;
		class?: string;
	}

	let { code, class: className = '' }: Props = $props();

	let option = $derived(languageOption(code));
</script>

<!--
	Flag image plus text code. The image has an empty alt because the text code and the language
	name next to it carry the meaning, so a screen reader reads the language once. The flag is a
	file under /flags (flag emoji do not draw on Windows).
-->
<span class="inline-flex items-center gap-1.5 {className}" data-language-badge={option.code}>
	<img
		src="/flags/{option.flag}.svg"
		alt=""
		width="18"
		height="12"
		class="h-3 w-[18px] shrink-0 rounded-[2px] ring-1 ring-black/10 dark:ring-white/20"
		draggable="false"
	/>
	<span class="text-xs font-medium tabular-nums">{option.badge}</span>
</span>
