import i18next from 'i18next';
import resourcesToBackend from 'i18next-resources-to-backend';
import type { i18n as i18nType } from 'i18next';
import { writable } from 'svelte/store';
import { FALLBACK_LANGUAGE, SUPPORTED_LANGUAGES } from './resolve.ts';
import {
	effectiveLanguage,
	isSupportedLanguage,
	persistLanguageSelection,
	startLanguage
} from './language.ts';

const createI18nStore = (i18n: i18nType) => {
	const i18nWritable = writable(i18n);

	i18n.on('initialized', () => {
		i18nWritable.set(i18n);
	});
	i18n.on('loaded', () => {
		i18nWritable.set(i18n);
	});
	i18n.on('added', () => i18nWritable.set(i18n));
	i18n.on('languageChanged', () => {
		i18nWritable.set(i18n);
	});
	return i18nWritable;
};

const createIsLoadingStore = (i18n: i18nType) => {
	const isLoading = writable(false);

	// if loaded resources are empty || {}, set loading to true
	i18n.on('loaded', (resources) => {
		// console.log('loaded:', resources);
		Object.keys(resources).length !== 0 && isLoading.set(false);
	});

	// if resources failed loading, set loading to true
	i18n.on('failedLoading', () => {
		isLoading.set(true);
	});

	return isLoading;
};

export const initI18n = () => {
	// Rocket: the language is the stored choice (one of the four) or the system language, else
	// en-US. The detector plugin is not used, so nothing is cached except an explicit choice.
	const lang = startLanguage();
	const loadResource = (language: string, namespace: string) =>
		import(`./locales/${language}/${namespace}.json`);
	i18next.use(resourcesToBackend(loadResource)).init({
		debug: false,
		lng: lang,
		fallbackLng: FALLBACK_LANGUAGE,
		supportedLngs: [...SUPPORTED_LANGUAGES],
		load: 'currentOnly',
		ns: 'translation',
		returnEmptyString: false,
		interpolation: {
			escapeValue: false // not needed for svelte as it escapes by default
		}
	});
	effectiveLanguage.set(lang);
	document.documentElement.setAttribute('lang', lang);
};
const i18n = createI18nStore(i18next);
const isLoadingStore = createIsLoadingStore(i18next);

export const getLanguages = async () => {
	const languages = (await import(`./locales/languages.json`)).default;
	return languages;
};
/**
 * Show `lang` at once. Only an explicit user choice passes persist = true, and then only a
 * difference from the system language is stored (choosing the system language deletes the key).
 * A value outside the four supported languages falls back to en-US.
 */
export const changeLanguage = (lang: string, persist = false) => {
	const next = isSupportedLanguage(lang) ? lang : FALLBACK_LANGUAGE;
	document.documentElement.setAttribute('lang', next);
	i18next.changeLanguage(next);
	effectiveLanguage.set(next);
	if (persist) {
		persistLanguageSelection(next);
	}
};
export default i18n;
export const isLoading = isLoadingStore;
