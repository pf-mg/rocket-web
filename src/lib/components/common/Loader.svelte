<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	interface Props {
		children?: import('svelte').Snippet;
		onvisible?: (e?: any) => void;
	}

	let { children, onvisible = () => {} }: Props = $props();

	let loaderElement: HTMLElement = $state<any>();

	let observer: any;
	let intervalId: any;

	onMount(() => {
		observer = new IntersectionObserver(
			(entries, observer) => {
				entries.forEach((entry) => {
					if (entry.isIntersecting) {
						intervalId = setInterval(() => {
							onvisible();
						}, 100);
						// onvisible();
						// observer.unobserve(loaderElement); // Stop observing until content is loaded
					} else {
						clearInterval(intervalId);
					}
				});
			},
			{
				root: null, // viewport
				rootMargin: '0px',
				threshold: 0.1 // When 10% of the loader is visible
			}
		);

		observer.observe(loaderElement);
	});

	onDestroy(() => {
		observer.disconnect();

		if (intervalId) {
			clearInterval(intervalId);
		}
	});
</script>

<div bind:this={loaderElement}>
	{@render children?.()}
</div>
