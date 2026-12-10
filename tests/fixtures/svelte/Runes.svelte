<script>
	let { title = '', onclick, children } = $props();
	let count = $state(0);
	let doubled = $derived(count * 2);

	$effect(() => {
		console.log(doubled);
	});
</script>

<button {onclick}>{title} {doubled}</button>
{@render children?.()}
