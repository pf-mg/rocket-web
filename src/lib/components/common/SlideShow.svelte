<script lang="ts">
	import { getContext, onDestroy, onMount } from 'svelte';
	import {
		GENERIC_SLIDE_ALT,
		slidePlan,
		staticSlideIndex,
		type OrgSlide
	} from '#lib/utils/orgBranding.ts';

	const i18n: any = getContext('i18n');

	interface Props {
		// Rocket: no bundled photos; the images come from the organization branding.
		slides?: OrgSlide[];
		duration?: number;
		// once: show each image a single time, stop on the last one and emit "done".
		once?: boolean;
		ondone?: () => void;
	}

	let { slides = [], duration = 6000, once = false, ondone = () => {} }: Props = $props();

	let selectedImageIdx = $state(0);
	let loaded: number[] = $state([0]);
	let timer: ReturnType<typeof setInterval> | undefined;

	const stop = () => {
		if (timer) clearInterval(timer);
		timer = undefined;
	};

	onMount(() => {
		const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		const plan = slidePlan(slides.length, reduceMotion, once);
		const last = slides.length - 1;

		if (plan === 'static') {
			// Reduced motion (or a single image): one static slide, no timer, no transition.
			selectedImageIdx = staticSlideIndex(slides.length, once);
			loaded = [selectedImageIdx];
			if (once) ondone();
			return;
		}
		if (plan === 'once') {
			// Short intro: images are small and cached, so load them all up front.
			loaded = slides.map((_, i) => i);
			timer = setInterval(() => {
				selectedImageIdx += 1;
				if (selectedImageIdx >= last) {
					stop();
					setTimeout(() => ondone(), duration);
				}
			}, duration);
			return;
		}
		loaded = [0, 1];
		timer = setInterval(() => {
			selectedImageIdx = (selectedImageIdx + 1) % slides.length;
			// Load only the current and the next image (keeps the first view light).
			const next = (selectedImageIdx + 1) % slides.length;
			if (!loaded.includes(next)) loaded = [...loaded, next];
		}, duration);
	});

	onDestroy(stop);
</script>

{#each slides as slide, idx (slide.url)}
	{#if loaded.includes(idx)}
		<img
			src={slide.url}
			alt={slide.alt === GENERIC_SLIDE_ALT ? $i18n.t(GENERIC_SLIDE_ALT) : slide.alt}
			aria-hidden={selectedImageIdx === idx ? undefined : 'true'}
			class="image"
			style="opacity: {selectedImageIdx === idx ? 1 : 0}; transform: scale({selectedImageIdx === idx
				? 1
				: 1.06});"
		/>
	{/if}
{/each}

<style>
	.image {
		position: absolute;
		top: 0;
		left: 0;
		width: 100%;
		height: 100%;
		object-fit: cover;
		object-position: center;
		transition:
			opacity 0.9s cubic-bezier(0.4, 0, 0.2, 1),
			transform 1.6s cubic-bezier(0.22, 1, 0.36, 1);
		will-change: opacity, transform;
		opacity: 0;
	}
	@media (prefers-reduced-motion: reduce) {
		.image {
			transition: none;
			will-change: auto;
		}
	}
</style>
