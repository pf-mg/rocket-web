<script>
	import { Toaster } from 'svelte-sonner';

	export let label = '';
	let count = $state(0);
</script>

<button onclick={() => count++}>{label} {count}</button>
<slot />
<Toaster />
