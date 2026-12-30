<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { effectiveTheme, selectTheme } from '#lib/utils/theme.ts';

	const i18n = getI18n();

	// The switch shows the effective theme. For an extra theme (oled-dark, her, rose-pine...) it
	// shows the dark or the light side, and moving it selects plain dark or plain light.
	let dark = $derived($effectiveTheme === 'dark');
</script>

<!--
	On/off switch with a sun and a moon. The position shows the effective theme: the knob is on
	the moon side for dark. The name is "Dark mode" in the effective language and aria-checked
	says whether it is on.
-->
<button
	type="button"
	role="switch"
	aria-checked={dark}
	aria-label={$i18n.t('Dark mode')}
	data-theme-switch
	class="relative flex items-center cursor-pointer mx-1 h-7 w-[3.25rem] shrink-0 rounded-full transition-colors border border-gray-200 dark:border-gray-700 {dark
		? 'bg-gray-800'
		: 'bg-gray-100'}"
	onclick={() => selectTheme(dark ? 'light' : 'dark')}
>
	<!-- Icons sit at both ends of the track; the knob covers the one for the current theme. -->
	<svg
		xmlns="http://www.w3.org/2000/svg"
		viewBox="0 0 24 24"
		fill="none"
		stroke="currentColor"
		stroke-width="2"
		stroke-linecap="round"
		stroke-linejoin="round"
		class="absolute left-1.5 size-4 text-amber-500"
		aria-hidden="true"
	>
		<circle cx="12" cy="12" r="4" />
		<path
			d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"
		/>
	</svg>
	<svg
		xmlns="http://www.w3.org/2000/svg"
		viewBox="0 0 24 24"
		fill="none"
		stroke="currentColor"
		stroke-width="2"
		stroke-linecap="round"
		stroke-linejoin="round"
		class="absolute right-1.5 size-4 text-indigo-300"
		aria-hidden="true"
	>
		<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
	</svg>
	<span
		class="absolute top-0.5 size-5 rounded-full bg-white shadow transition-all {dark
			? 'left-[1.625rem]'
			: 'left-0.5'}"
		aria-hidden="true"
	></span>
</button>
