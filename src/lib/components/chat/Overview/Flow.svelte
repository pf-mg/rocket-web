<script lang="ts">
	import { theme } from '#lib/stores/index.ts';
	import { Background, Controls, SvelteFlow, BackgroundVariant } from '@xyflow/svelte';

	let { nodes = $bindable([]), nodeTypes, edges = $bindable([]), onnodeclick = () => {} } = $props();

	let colorMode = $derived(
		$theme.includes('dark')
			? 'dark'
			: $theme === 'system'
				? window.matchMedia('(prefers-color-scheme: dark)').matches
					? 'dark'
					: 'light'
				: 'light'
	);
</script>

<SvelteFlow
	bind:nodes
	bind:edges
	{nodeTypes}
	fitView
	minZoom={0.001}
	{...({ colorMode } as any)}
	nodesConnectable={false}
	nodesDraggable={false}
	onnodeclick={(e) => onnodeclick(e)}
	oninit={() => {
		console.log('Flow initialized');
	}}
>
	<Controls showLock={false} />
	<Background variant={BackgroundVariant.Dots} />
</SvelteFlow>
