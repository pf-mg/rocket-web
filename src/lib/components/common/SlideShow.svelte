<script lang="ts">
import { onDestroy, onMount } from 'svelte';

// Rocket: no bundled photos; the images come from the organization branding.
export let imageUrls: string[] = [];
export let duration = 6000;

let selectedImageIdx = 0;
let loaded: number[] = [0];
let timer: ReturnType<typeof setInterval> | undefined;

const bg = (url: string, idx: number, ready: number[]) =>
ready.includes(idx) ? "background-image: url('" + url + "');" : '';

onMount(() => {
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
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

onDestroy(() => {
if (timer) clearInterval(timer);
});
</script>

{#each imageUrls as imageUrl, idx (imageUrl)}
<div
aria-hidden="true"
class="image"
style="opacity: {selectedImageIdx === idx ? 1 : 0}; {bg(imageUrl, idx, loaded)}"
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
transition: opacity 1s ease-in-out;
opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
.image {
transition: none;
}
}
</style>