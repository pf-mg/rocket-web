<script lang="ts">
	
	interface Props {
		// Web_Credit required by the base project's attribution terms. Rocket_Web patch.
		className?: string;
	}

	let { className = '' }: Props = $props();
</script>

<div class="text-xs text-gray-500 {className}" data-testid="web-credit">
	Powered by
	<a
		class="underline font-medium"
		href="https://openwebui.com"
		target="_blank"
		rel="noopener noreferrer">Open WebUI</a
	>
</div>
