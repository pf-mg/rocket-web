<script lang="ts">
	import { WEBUI_BASE_URL } from '#lib/constants.ts';
	import { safeImageSrc } from '#lib/utils/rocketRender.ts';

	interface Props {
		className?: string;
		src?: any;
	}

	let { className = 'size-8', src = `${WEBUI_BASE_URL}/static/favicon.png` }: Props = $props();
</script>

<img
	crossorigin="anonymous"
	src={safeImageSrc(src === '' ? `${WEBUI_BASE_URL}/static/favicon.png` : src, '/user.png')}
	class=" {className} object-cover rounded-full -translate-y-[1px]"
	alt="profile"
	draggable="false"
/>
