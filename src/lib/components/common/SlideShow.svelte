<script lang="ts">
	import { onDestroy, onMount } from 'svelte';



	interface Props {
		// Rocket: no bundled photos; the images come from the organization branding.
		imageUrls?: string[];
		duration?: number;
		// once: show each image a single time, stop on the last one and emit "done".
		once?: boolean;
		ondone?: () => void;
	}

	let { imageUrls = [], duration = 6000, once = false, ondone = () => {} }: Props = $props();

let selectedImageIdx = $state(0);
let loaded: number[] = $state([0]);
let timer: ReturnType<typeof setInterval> | undefined;

const bg = (url: string, idx: number, ready: number[]) =>
ready.includes(idx) ? "background-image: url('" + url + "');" : '';

const stop = () => {
if (timer) clearInterval(timer);
timer = undefined;
};

onMount(() => {
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const last = imageUrls.length - 1;
if (once) {
// Short intro: images are small and cached, so load them all up front.
loaded = imageUrls.map((_, i) => i);
if (reduceMotion || last <= 0) {
selectedImageIdx = Math.max(last, 0);
ondone();
return;
}
timer = setInterval(() => {
selectedImageIdx += 1;
if (selectedImageIdx >= last) {
stop();
setTimeout(() => ondone(), duration);
}
}, duration);
return;
}
if (imageUrls.length > 1 && !reduceMotion) {
loaded = [0, 1];
timer = setInterval(() => {
selectedImageIdx = (selectedImageIdx + 1) % imageUrls.length;
// Load only the current and the next image (keeps the first view light).
const next = (selectedImageIdx + 1) % imageUrls.length;
if (!loaded.includes(next)) loaded = [...loaded, next];
}, duration);
}
});

onDestroy(stop);
</script>

{#each imageUrls as imageUrl, idx (imageUrl)}
<div
aria-hidden="true"
class="image"
		style="opacity: {selectedImageIdx === idx ? 1 : 0}; transform: scale({selectedImageIdx === idx ? 1 : 1.06}); {bg(imageUrl, idx, loaded)}"
></div>
{/each}

<style>
.image {
position: absolute;
top: 0;
left: 0;
width: 100%;
height: 100%;
background-size: cover;
background-position: center;
		transition:
			opacity 0.9s cubic-bezier(0.4, 0, 0.2, 1),
			transform 1.6s cubic-bezier(0.22, 1, 0.36, 1);
		will-change: opacity, transform;
opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
.image {
transition: none;
}
}
</style>