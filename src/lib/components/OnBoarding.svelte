<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
import { getContext } from 'svelte';
import ArrowRightCircle from './icons/ArrowRightCircle.svelte';

const i18n = getI18n();

// Rocket: intro shown before the sign-in panel. The phrase builds up once,
// in three parts on one line, and stays; then the continue arrow appears.
interface Props {
show?: boolean;
// true when organization slides are behind; otherwise the brand gradient.
hasSlides?: boolean;
oncontinue?: () => void;
}

let { show = true, hasSlides = false, oncontinue = () => {} }: Props = $props();
</script>

{#if show}
<div
class="rocket-intro fixed inset-0 z-50 text-white"
style={hasSlides
? ''
: 'background: linear-gradient(160deg, #0B0C0E 0%, #0B0C0E 45%, #2A2410 100%);'}
>
<!-- Over org slides a uniform 60% black layer keeps the white text at >= 4.5:1 even on a
     pure white image (white * 0.4 = #666 -> 5.7:1). The gradient only adds to it. -->
{#if hasSlides}
<div class="absolute inset-0 bg-black/60 pointer-events-none"></div>
{/if}
<div
class="absolute inset-0 bg-linear-to-t from-black/80 via-black/30 to-transparent pointer-events-none"
></div>

<div class="relative h-full flex flex-col justify-end items-center pb-16 px-6 text-center">
<p class="rocket-phrase font-secondary leading-tight md:whitespace-nowrap">
<span class="part" style="--d: 300ms">{$i18n.t('Human potential.')}</span>
<span class="part" style="--d: 1100ms">{$i18n.t('Artificial intelligence.')}</span>
<span class="part" style="--d: 1900ms">{$i18n.t('Institutional purpose.')}</span>
</p>

<div class="part mt-10 flex flex-col items-center" style="--d: 2800ms">
<button
class="flex p-1 rounded-full bg-white/10 hover:bg-white/20 transition"
aria-label={$i18n.t('Continue')}
onclick={() => oncontinue()}
>
<ArrowRightCircle className="size-8" />
</button>
<div class="mt-2 font-primary text-base font-medium">{$i18n.t('Continue')}</div>
</div>
</div>
</div>
{/if}

<style>
.part {
display: inline-block;
opacity: 0;
transform: translateY(8px);
filter: blur(4px);
animation: rocket-part-in 900ms cubic-bezier(0.22, 1, 0.36, 1) var(--d) forwards;
}
.rocket-phrase {
	font-size: clamp(1.5rem, 2.6vw, 3.25rem);
}
.rocket-phrase .part + .part {
margin-left: 0.05em;
}
@keyframes rocket-part-in {
to {
opacity: 1;
transform: none;
filter: none;
}
}
@media (prefers-reduced-motion: reduce) {
.part {
animation: none;
opacity: 1;
transform: none;
filter: none;
}
}
</style>