<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { fade } from 'svelte/transition';

	import { flyAndScale } from '#lib/utils/transitions/index.ts';

	interface Props {
		show?: boolean;
		size?: string;
		containerClassName?: string;
		className?: string;
		children?: import('svelte').Snippet;
	}

	let {
		show = $bindable(true),
		size = 'md',
		containerClassName = 'p-3',
		className = 'bg-white dark:bg-gray-900 rounded-2xl',
		children
	}: Props = $props();

	let modalElement = $state<any>(null);
	let mounted = false;

	const sizeToWidth = (size: any) => {
		if (size === 'full') {
			return 'w-full';
		}
		if (size === 'xs') {
			return 'w-[16rem]';
		} else if (size === 'sm') {
			return 'w-[30rem]';
		} else if (size === 'md') {
			return 'w-[42rem]';
		} else {
			return 'w-[56rem]';
		}
	};

	const handleKeyDown = (event: KeyboardEvent) => {
		if (event.key === 'Escape' && isTopModal()) {
			console.log('Escape');
			show = false;
		}
	};

	const isTopModal = () => {
		const modals = document.getElementsByClassName('modal');
		return modals.length && modals[modals.length - 1] === modalElement;
	};

	onMount(() => {
		mounted = true;
	});

	// Mover o elemento e prender a rolagem. Roda depois da renderização e acompanha
	// `modalElement`, para funcionar também quando o Modal já nasce com show=true
	// (por exemplo dentro de um {#key}).
	$effect(() => {
		if (show && modalElement) {
			document.body.appendChild(modalElement);
			window.addEventListener('keydown', handleKeyDown);
			document.body.style.overflow = 'hidden';
		}
	});

	// pre-effect: must run before {#if show} removes the element from the DOM
	$effect.pre(() => {
		if (!show && modalElement) {
			window.removeEventListener('keydown', handleKeyDown);
			if (modalElement.parentNode === document.body) {
				document.body.removeChild(modalElement);
			}
			document.body.style.overflow = 'unset';
		}
	});

	onDestroy(() => {
		// Não escreve show = false aqui: com bind:show isso fecharia o Modal novo quando um
		// {#key} recria o componente (a instância antiga é destruída depois de o pai abrir a nova).
		window.removeEventListener('keydown', handleKeyDown);
		if (modalElement && modalElement.parentNode === document.body) {
			document.body.removeChild(modalElement);
			document.body.style.overflow = 'unset';
		}
	});
</script>

{#if show}
	<!-- svelte-ignore a11y_click_events_have_key_events -->
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div
		bind:this={modalElement}
		class="modal fixed top-0 right-0 left-0 bottom-0 bg-black/60 w-full h-screen max-h-[100dvh] {containerClassName} flex justify-center z-9999 overflow-y-auto overscroll-contain"
		in:fade={{ duration: 10 }}
		onmousedown={() => {
			show = false;
		}}
	>
		<div
			class="m-auto max-w-full {sizeToWidth(size)} {size !== 'full'
				? 'mx-2'
				: ''} shadow-3xl min-h-fit scrollbar-hidden {className}"
			in:flyAndScale
			onmousedown={(e) => {
				e.stopPropagation();
			}}
		>
			{@render children?.()}
		</div>
	</div>
{/if}

<style>
	.modal-content {
		animation: scaleUp 0.1s ease-out forwards;
	}

	@keyframes scaleUp {
		from {
			transform: scale(0.985);
			opacity: 0;
		}
		to {
			transform: scale(1);
			opacity: 1;
		}
	}
</style>
