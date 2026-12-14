<script context="module">
	export let moduleFlag = 1;
</script>

<script>
	import { createEventDispatcher, beforeUpdate, afterUpdate } from 'svelte';
	import Child from './Child.svelte';
	import { Toaster } from 'svelte-sonner';

	export let title = '';
	export let count = 0;

	const dispatch = createEventDispatcher();
	// export let comentado = 1;
	const text = '$: does not count and export let does not count';

	$: doubled = count * 2;

	beforeUpdate(() => {});
	afterUpdate(() => {});

	const c = new Child({ target: document.body });
	const all = $$props;
	const rest = $$restProps;
	const hasSlot = $$slots.default;
</script>

<!-- <slot name="comentado" /> -->
<button on:click={() => dispatch('x')} on:keydown={() => {}}>{title} {doubled}</button>
<slot />
<Child slot="footer" />
<Toaster />
