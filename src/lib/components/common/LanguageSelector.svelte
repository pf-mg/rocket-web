<script lang="ts">
	import { tick } from 'svelte';
	import { getI18n } from '#lib/i18n/context.ts';
	import { changeLanguage } from '#lib/i18n/index.ts';
	import { effectiveLanguage, LANGUAGE_OPTIONS, languageOption } from '#lib/i18n/language.ts';
	import LanguageBadge from './LanguageBadge.svelte';

	const i18n = getI18n();

	interface Props {
		/** Effective language. Defaults to the shared store, which the settings dialog also uses. */
		value?: string;
		/** Called with the chosen language. Defaults to changeLanguage(lang, true). */
		onSelect?: (lang: string) => void;
	}

	let { value = undefined, onSelect = (lang: string) => changeLanguage(lang, true) }: Props =
		$props();

	let current = $derived(languageOption(value ?? $effectiveLanguage));

	let open = $state(false);
	let active = $state(0);
	let root: HTMLElement | undefined = $state();
	let button: HTMLButtonElement | undefined = $state();
	let listbox: HTMLUListElement | undefined = $state();

	const uid = Math.random().toString(36).slice(2, 8);
	const listId = `language-list-${uid}`;
	const optionId = (index: number) => `language-option-${uid}-${index}`;

	const openList = async () => {
		active = Math.max(
			0,
			LANGUAGE_OPTIONS.findIndex((option) => option.code === current.code)
		);
		open = true;
		await tick();
		listbox?.focus();
	};

	const closeList = (restoreFocus = true) => {
		open = false;
		if (restoreFocus) button?.focus();
	};

	const choose = (index: number) => {
		const option = LANGUAGE_OPTIONS[index];
		closeList();
		if (option) onSelect(option.code);
	};

	const onButtonKeydown = (event: KeyboardEvent) => {
		if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
			event.preventDefault();
			openList();
		}
	};

	const onListKeydown = (event: KeyboardEvent) => {
		const last = LANGUAGE_OPTIONS.length - 1;
		switch (event.key) {
			case 'ArrowDown':
				event.preventDefault();
				active = Math.min(last, active + 1);
				break;
			case 'ArrowUp':
				event.preventDefault();
				active = Math.max(0, active - 1);
				break;
			case 'Home':
				event.preventDefault();
				active = 0;
				break;
			case 'End':
				event.preventDefault();
				active = last;
				break;
			case 'Enter':
			case ' ':
				event.preventDefault();
				choose(active);
				break;
			case 'Escape':
				event.preventDefault();
				event.stopPropagation();
				closeList();
				break;
			case 'Tab':
				closeList(false);
				break;
		}
	};

	const onWindowPointerDown = (event: Event) => {
		if (open && root && !root.contains(event.target as Node)) closeList(false);
	};
</script>

<svelte:window onpointerdown={onWindowPointerDown} />

<div class="relative" bind:this={root} data-language-selector>
	<button
		bind:this={button}
		type="button"
		class="flex items-center gap-1 cursor-pointer px-2 py-2 rounded-xl hover:bg-gray-50 dark:hover:bg-gray-850 transition text-gray-600 dark:text-gray-400"
		aria-haspopup="listbox"
		aria-expanded={open}
		aria-controls={open ? listId : undefined}
		aria-label="{$i18n.t('Language')}: {current.name}"
		onclick={() => (open ? closeList() : openList())}
		onkeydown={onButtonKeydown}
	>
		<LanguageBadge code={current.code} />
	</button>

	{#if open}
		<ul
			bind:this={listbox}
			id={listId}
			role="listbox"
			tabindex="0"
			aria-label={$i18n.t('Language')}
			aria-activedescendant={optionId(active)}
			class="absolute right-0 top-full mt-1 z-50 min-w-48 max-w-[90vw] rounded-xl border border-gray-100 dark:border-gray-800 bg-white dark:bg-gray-850 p-1 shadow-lg text-sm text-gray-800 dark:text-gray-100 outline-hidden"
			onkeydown={onListKeydown}
		>
			{#each LANGUAGE_OPTIONS as option, index (option.code)}
				<!-- svelte-ignore a11y_click_events_have_key_events -->
				<li
					id={optionId(index)}
					role="option"
					aria-selected={option.code === current.code}
					class="flex items-center gap-2 px-2.5 py-1.5 rounded-lg cursor-pointer {index === active
						? 'bg-gray-100 dark:bg-gray-800'
						: ''} {option.code === current.code ? 'font-medium' : ''}"
					onclick={() => choose(index)}
					onpointerenter={() => (active = index)}
				>
					<LanguageBadge code={option.code} class="w-[4.5rem]" />
					<span lang={option.code}>{option.name}</span>
				</li>
			{/each}
		</ul>
	{/if}
</div>
