// Language state of Rocket Web: the effective language store, the storage rules and the list of
// languages the selector shows. The rules themselves live in resolve.ts.
import { writable, get } from 'svelte/store';
import {
	FALLBACK_LANGUAGE,
	SUPPORTED_LANGUAGES,
	languageToStore,
	resolveLanguage,
	sanitizeStored,
	type SupportedLanguage
} from './resolve.ts';

/** Same key the app has always used for an explicit language choice. */
export const LANGUAGE_STORAGE_KEY = 'locale';

export type LanguageOption = {
	code: SupportedLanguage;
	/** Short text code shown next to the flag. */
	badge: string;
	/** Flag file under /flags (a plain image, never an emoji). */
	flag: string;
	/** Name in the language itself. */
	name: string;
};

export const LANGUAGE_OPTIONS: readonly LanguageOption[] = [
	{ code: 'en-US', badge: 'EN-US', flag: 'us', name: 'English' },
	{ code: 'pt-BR', badge: 'PT-BR', flag: 'br', name: 'Português (Brasil)' },
	{ code: 'es-ES', badge: 'ES-ES', flag: 'es', name: 'Español' },
	{ code: 'zh-CN', badge: 'ZH-CN', flag: 'cn', name: '中文 (简体)' }
];

export const languageOption = (code: string | null | undefined): LanguageOption =>
	LANGUAGE_OPTIONS.find((option) => option.code === code) ??
	LANGUAGE_OPTIONS.find((option) => option.code === FALLBACK_LANGUAGE)!;

/** The language the interface shows now. Components read it; changeLanguage() writes it. */
export const effectiveLanguage = writable<SupportedLanguage>(FALLBACK_LANGUAGE);

/** navigator.languages, else [navigator.language], else []. */
export const getSystemLanguages = (): string[] => {
	try {
		const nav = globalThis.navigator;
		if (nav?.languages && nav.languages.length > 0) return [...nav.languages];
		if (nav?.language) return [nav.language];
	} catch {
		// fall through
	}
	return [];
};

/** Unreadable storage (private mode, blocked) counts as no override. */
export const readStoredLanguage = (): string | null => {
	try {
		return globalThis.localStorage?.getItem(LANGUAGE_STORAGE_KEY) ?? null;
	} catch {
		return null;
	}
};

const writeStoredLanguage = (value: SupportedLanguage | null) => {
	try {
		if (value === null) globalThis.localStorage?.removeItem(LANGUAGE_STORAGE_KEY);
		else globalThis.localStorage?.setItem(LANGUAGE_STORAGE_KEY, value);
	} catch {
		// The choice stays in memory for this session.
	}
};

/**
 * Start sequence: read the stored value, delete it when it is not one of the four (for example
 * `ja` written by an earlier version), then resolve against the system list.
 */
export const startLanguage = (): SupportedLanguage => {
	const stored = readStoredLanguage();
	if (stored !== null && sanitizeStored(stored) === null) writeStoredLanguage(null);
	return resolveLanguage(getSystemLanguages(), stored);
};

/** Store a user selection: only a difference from the system language is kept. */
export const persistLanguageSelection = (selected: SupportedLanguage) => {
	writeStoredLanguage(languageToStore(selected, getSystemLanguages()));
};

export const isSupportedLanguage = (value: unknown): value is SupportedLanguage =>
	typeof value === 'string' && (SUPPORTED_LANGUAGES as readonly string[]).includes(value);

/** Locale for Intl and Date formatting: the effective language. */
export const formatLocale = (): SupportedLanguage => get(effectiveLanguage);
