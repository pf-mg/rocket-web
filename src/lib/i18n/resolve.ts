// Pure rules for the language and the theme (no DOM, no storage, no imports).
//
// The three Rocket tools keep one copy of this module each, with the same names and tests.
// A choice is stored only when it differs from what the system would give; selecting the system
// value deletes the stored one. A stored value outside the supported set is ignored.

export const SUPPORTED_LANGUAGES = ['en-US', 'pt-BR', 'es-ES', 'zh-CN'] as const;
export type SupportedLanguage = (typeof SUPPORTED_LANGUAGES)[number];
export const FALLBACK_LANGUAGE: SupportedLanguage = 'en-US';

// Language subtag -> supported language. zh-TW, zh-Hant and zh-HK match by the subtag `zh`.
const BY_SUBTAG: Readonly<Record<string, SupportedLanguage>> = {
	en: 'en-US',
	pt: 'pt-BR',
	es: 'es-ES',
	zh: 'zh-CN'
};

const TAG_SHAPE = /^[a-z]{2,3}(?:[-_][a-z0-9]{1,8})*$/i;

/** Map one BCP 47 tag to a supported language by its language subtag, or null. */
export function matchTag(tag: string): SupportedLanguage | null {
	if (typeof tag !== 'string' || !TAG_SHAPE.test(tag)) return null;
	const subtag = tag.split(/[-_]/, 1)[0].toLowerCase();
	return Object.prototype.hasOwnProperty.call(BY_SUBTAG, subtag) ? BY_SUBTAG[subtag] : null;
}

/** Language derived from the system list alone: first match, else the fallback. */
export function systemLanguage(systemList: readonly string[]): SupportedLanguage {
	for (const tag of systemList ?? []) {
		const match = matchTag(tag);
		if (match) return match;
	}
	return FALLBACK_LANGUAGE;
}

/** Keep a stored value only when it is exactly one of the four supported tags. */
export function sanitizeStored(stored: string | null | undefined): SupportedLanguage | null {
	return typeof stored === 'string' && (SUPPORTED_LANGUAGES as readonly string[]).includes(stored)
		? (stored as SupportedLanguage)
		: null;
}

/** Effective language: the valid stored override, else the system language. */
export function resolveLanguage(
	systemList: readonly string[],
	stored: string | null | undefined
): SupportedLanguage {
	return sanitizeStored(stored) ?? systemLanguage(systemList);
}

/** What to write after a user selection: the value to store, or null to delete the key. */
export function languageToStore(
	selected: SupportedLanguage,
	systemList: readonly string[]
): SupportedLanguage | null {
	return selected === systemLanguage(systemList) ? null : selected;
}

export type Theme = 'light' | 'dark';

/** Only `light` and `dark` are overrides. Anything else (including `system`) means none. */
export function sanitizeTheme(stored: string | null | undefined): Theme | null {
	return stored === 'light' || stored === 'dark' ? stored : null;
}

export function resolveTheme(system: Theme, stored: string | null | undefined): Theme {
	return sanitizeTheme(stored) ?? system;
}

export function themeToStore(selected: Theme, system: Theme): Theme | null {
	return selected === system ? null : selected;
}
