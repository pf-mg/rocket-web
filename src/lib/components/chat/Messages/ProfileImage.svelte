<script lang="ts">
	import { WEBUI_BASE_URL } from '$lib/constants';
	import { safeImageSrc } from '$lib/utils/rocketRender';

	export let className = 'size-8';
	export let src = `${WEBUI_BASE_URL}/static/favicon.png`;
</script>

<img
	crossorigin="anonymous"
	src={safeImageSrc(src === '' ? `${WEBUI_BASE_URL}/static/favicon.png` : src, '/user.png')}
	class=" {className} object-cover rounded-full -translate-y-[1px]"
	alt="profile"
	draggable="false"
/>
