<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { getContext, onDestroy, tick, untrack } from 'svelte';
	import { useSvelteFlow, useNodesInitialized, useSvelteFlowStore } from '@xyflow/svelte';

	const i18n = getI18n();

	import { models, showOverview, user } from '#lib/stores/index.ts';

	import '@xyflow/svelte/dist/style.css';

	import CustomNode from './Overview/Node.svelte';
	import Flow from './Overview/Flow.svelte';
	import XMark from '../icons/XMark.svelte';
	import ArrowLeft from '../icons/ArrowLeft.svelte';

	let { history, onclose = () => {}, onnodeclick = (_e: any) => {} } = $props();

	const store = useSvelteFlowStore();
	const { fitView } = useSvelteFlow();
	const nodesInitialized = useNodesInitialized();

	let selectedMessageId: any = null;

	let nodes = $state.raw<any[]>([]);
	let edges = $state.raw<any[]>([]);

	const nodeTypes = {
		custom: CustomNode
	};

	$effect(() => {
		if (history) {
			untrack(() => drawFlow());
		}
	});

	$effect(() => {
		if (history && history.currentId) {
			untrack(() => focusNode());
		}
	});

	const focusNode = async () => {
		if (selectedMessageId === null) {
			await fitView({ nodes: [{ id: history.currentId }] });
		} else {
			await fitView({ nodes: [{ id: selectedMessageId }] });
		}

		selectedMessageId = null;
	};

	const drawFlow = () => {
		const nodeList: any[] = [];
		const edgeList: any[] = [];
		const levelOffset = 150; // Vertical spacing between layers
		const siblingOffset = 250; // Horizontal spacing between nodes at the same layer

		// Map to keep track of node positions at each level
		let positionMap = new Map();

		// Create nodes and map children to ensure alignment in width
		let layerWidths: any = {}; // Track widths of each layer

		Object.keys(history.messages).forEach((id) => {
			const message = history.messages[id];
			const level = message.parentId ? (positionMap.get(message.parentId)?.level ?? -1) + 1 : 0;
			if (!layerWidths[level]) layerWidths[level] = 0;

			positionMap.set(id, {
				id: message.id,
				level,
				position: layerWidths[level]++
			});
		});

		// Adjust positions based on siblings count to centralize vertical spacing
		Object.keys(history.messages).forEach((id) => {
			const pos = positionMap.get(id);
			const xOffset = pos.position * siblingOffset;
			const y = pos.level * levelOffset;
			const x = xOffset;

			nodeList.push({
				id: pos.id,
				type: 'custom',
				data: {
					user: $user,
					message: history.messages[id],
					model: $models.find((model) => model.id === history.messages[id].model)
				},
				position: { x, y }
			});

			// Create edges
			const parentId = history.messages[id].parentId;
			if (parentId) {
				edgeList.push({
					id: parentId + '-' + pos.id,
					source: parentId,
					target: pos.id,
					selectable: false,
					class: ' dark:fill-gray-300 fill-gray-300',
					type: 'smoothstep',
					animated: history.currentId === id || recurseCheckChild(id, history.currentId)
				});
			}
		});

		edges = edgeList;
		nodes = nodeList;
	};

	const recurseCheckChild = (nodeId: any, currentId: any) => {
		const node = history.messages[nodeId];
		return (
			node.childrenIds &&
			node.childrenIds.some((id: any) => id === currentId || recurseCheckChild(id, currentId))
		);
	};

	$effect(() => {
		if (nodesInitialized.current) {
			untrack(async () => {
				await tick();
				await fitView({ nodes: [{ id: history.currentId }] });
			});
		}
	});

	$effect(() => {
		if (store.width || store.height) {
			untrack(() => fitView({ nodes: [{ id: history.currentId }] }));
		}
	});

	onDestroy(() => {
		nodes = [];
		edges = [];
	});

	const handleNodeClick = ({ node }: any) => {
		onnodeclick({ detail: { node } });
		selectedMessageId = node.data.message.id;
		fitView({ nodes: [{ id: selectedMessageId }] });
	};
</script>

<div class="w-full h-full relative">
	<div class=" absolute z-50 w-full flex justify-between dark:text-gray-100 px-4 py-3.5">
		<div class="flex items-center gap-2.5">
			<button
				class="self-center p-0.5"
				onclick={() => {
					showOverview.set(false);
				}}
			>
				<ArrowLeft className="size-3.5" />
			</button>
			<div class=" text-lg font-medium self-center font-primary">{$i18n.t('Chat Overview')}</div>
		</div>
		<button
			class="self-center p-0.5"
			onclick={() => {
				onclose();
				showOverview.set(false);
			}}
		>
			<XMark className="size-3.5" />
		</button>
	</div>

	{#if nodes.length > 0}
		<Flow bind:nodes bind:edges {nodeTypes} onnodeclick={handleNodeClick} />
	{/if}
</div>
