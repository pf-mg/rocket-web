import { getContext } from 'svelte';
import type { Writable } from 'svelte/store';
import type { i18n as i18nType } from 'i18next';

/** Typed access to the i18n store that the root layout provides with setContext('i18n'). */
export const getI18n = (): Writable<i18nType> => getContext<Writable<i18nType>>('i18n');
