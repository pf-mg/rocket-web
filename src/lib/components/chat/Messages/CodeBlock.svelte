<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import mermaid from 'mermaid';

	import { v4 as uuidv4 } from 'uuid';

	import { getContext, onMount, tick, onDestroy, untrack } from 'svelte';
	import { copyToClipboard } from '#lib/utils/index.ts';

	import 'highlight.js/styles/github-dark.min.css';

	import CodeEditor from '#lib/components/common/CodeEditor.svelte';
	import SvgPanZoom from '#lib/components/common/SVGPanZoom.svelte';
	import { toast } from 'svelte-sonner';
	import ChevronUp from '#lib/components/icons/ChevronUp.svelte';
	import ChevronUpDown from '#lib/components/icons/ChevronUpDown.svelte';

	const i18n = getI18n();





	interface Props {
		id?: string;
		onSave?: any;
		onCode?: any;
		save?: boolean;
		collapsed?: boolean;
		token: any;
		lang?: string;
		code?: string;
		attributes?: any;
		className?: string;
		editorClassName?: string;
		stickyButtonsClassName?: string;
	}

	let {
		id = '',
		onSave = (e: any) => {},
		onCode = (e: any) => {},
		save = false,
		collapsed = $bindable(false),
		token,
		lang = '',
		code = $bindable(''),
		attributes = {},
		className = 'my-2',
		editorClassName = '',
		stickyButtonsClassName = 'top-8'
	}: Props = $props();

	let _code = $state('');

	const updateCode = () => {
		_code = code;
	};

	let _token = $state.raw<any>(null);

	let mermaidHtml = $state<any>(null);

	let highlightedCode: any = null;
	let copied = $state(false);
	let saved = $state(false);

	const collapseCodeBlock = () => {
		collapsed = !collapsed;
	};

	const saveCode = () => {
		saved = true;

		code = _code;
		onSave(code);

		setTimeout(() => {
			saved = false;
		}, 1000);
	};

	const copyCode = async () => {
		copied = true;
		await copyToClipboard(code);

		setTimeout(() => {
			copied = false;
		}, 1000);
	};

	let debounceTimeout;

	const drawMermaidDiagram = async () => {
		try {
			if (await mermaid.parse(code)) {
				const { svg } = await mermaid.render(`mermaid-${uuidv4()}`, code);
				mermaidHtml = svg;
			}
		} catch (error) {
			console.log('Error:', error);
		}
	};

	const render = async () => {
		if (lang === 'mermaid' && (token?.raw ?? '').slice(-4).includes('```')) {
			(async () => {
				await drawMermaidDiagram();
			})();
		}
	};




	onMount(async () => {
		console.log('codeblock', lang, code);

		if (lang) {
			onCode({ lang, code });
		}
		if (document.documentElement.classList.contains('dark')) {
			mermaid.initialize({
				startOnLoad: true,
				theme: 'dark',
				securityLevel: 'strict'
			});
		} else {
			mermaid.initialize({
				startOnLoad: true,
				theme: 'default',
				securityLevel: 'strict'
			});
		}
	});
	$effect.pre(() => {
		if (code) {
			untrack(() => updateCode());
		}
	});
	$effect.pre(() => {
		if (token) {
			if (JSON.stringify(token) !== JSON.stringify(untrack(() => _token))) {
				_token = token;
			}
		}
	});
	$effect.pre(() => {
		if (_token) {
			untrack(() => render());
		}
	});
	$effect.pre(() => {
		const detail = { lang, code };
		untrack(() => onCode(detail));
	});
</script>

<div>
	<div class="relative {className} flex flex-col rounded-lg" dir="ltr">
		{#if lang === 'mermaid'}
			{#if mermaidHtml}
				<SvgPanZoom
					className=" border border-gray-100 dark:border-gray-850 rounded-lg max-h-fit overflow-hidden"
					svg={mermaidHtml}
					content={_token!.text}
				/>
			{:else}
				<pre class="mermaid">{code}</pre>
			{/if}
		{:else}
			<div class="text-text-300 absolute pl-4 py-1.5 text-xs font-medium dark:text-white">
				{lang}
			</div>

			<div
				class="sticky {stickyButtonsClassName} mb-1 py-1 pr-2.5 flex items-center justify-end z-10 text-xs text-black dark:text-white"
			>
				<div class="flex items-center gap-0.5 translate-y-[1px]">
					<button
						class="flex gap-1 items-center bg-none border-none bg-gray-50 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 transition rounded-md px-1.5 py-0.5"
						onclick={collapseCodeBlock}
					>
						<div>
							<ChevronUpDown className="size-3" />
						</div>

						<div>
							{collapsed ? $i18n.t('Expand') : $i18n.t('Collapse')}
						</div>
					</button>

					{#if save}
						<button
							class="save-code-button bg-none border-none bg-gray-50 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 transition rounded-md px-1.5 py-0.5"
							onclick={saveCode}
						>
							{saved ? $i18n.t('Saved') : $i18n.t('Save')}
						</button>
					{/if}

					<button
						class="copy-code-button bg-none border-none bg-gray-50 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 transition rounded-md px-1.5 py-0.5"
						onclick={copyCode}>{copied ? $i18n.t('Copied') : $i18n.t('Copy')}</button
					>
				</div>
			</div>

			<div
				class="language-{lang} rounded-t-lg -mt-8 {editorClassName
					? editorClassName
					: 'rounded-b-lg'} overflow-hidden"
			>
				<div class=" pt-7 bg-gray-50 dark:bg-gray-850"></div>

				{#if !collapsed}
					<CodeEditor
						value={code}
						{id}
						{lang}
						onSave={() => {
							saveCode();
						}}
						onChange={(value: any) => {
							_code = value;
						}}
					/>
				{:else}
					<div
						class="bg-gray-50 dark:bg-black dark:text-white rounded-b-lg! pt-2 pb-2 px-4 flex flex-col gap-2 text-xs"
					>
						<span class="text-gray-500 italic">
							{$i18n.t('{{COUNT}} hidden lines', {
								COUNT: code.split('\n').length
							})}
						</span>
					</div>
				{/if}
			</div>

			{#if !collapsed}
				<div
					id="plt-canvas-{id}"
					class="bg-gray-50 dark:bg-[#202123] dark:text-white max-w-full overflow-x-auto scrollbar-hidden"
				></div>
			{/if}
		{/if}
	</div>
</div>
