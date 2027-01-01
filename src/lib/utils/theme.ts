// Theme state of Rocket Web: the stored setting, the system theme, the effective theme and the
// switch behind the header Theme_Switch. The light/dark rules are in i18n/resolve.ts; the inline
// script of app.html applies the same rules before the first paint (see theme-switch tests).
import { derived, get, writable } from 'svelte/store';
import { themeToStore, type Theme } from '../i18n/resolve.ts';

/** Same key the app has always used. A missing key or `system` means no override. */
export const THEME_STORAGE_KEY = 'theme';

// Themes of the settings dialog, by the light or dark side they belong to (Requirement 6.11).
export const DARK_THEMES = ['dark', 'rose-pine', 'rose-pine dark', 'oled-dark', 'her'] as const;
export const LIGHT_THEMES = ['light', 'rose-pine-dawn', 'rose-pine-dawn light'] as const;

/** The side a stored setting belongs to, or null for `system`, empty and unknown values. */
export const themeSide = (raw: string | null | undefined): Theme | null => {
	if ((DARK_THEMES as readonly string[]).includes(raw as string)) return 'dark';
	if ((LIGHT_THEMES as readonly string[]).includes(raw as string)) return 'light';
	return null;
};

/** Effective theme: the side of the stored setting, else the system theme. */
export const effectiveThemeOf = (raw: string | null | undefined, system: Theme): Theme =>
	themeSide(raw) ?? system;

export type ThemePlan = {
	classes: string[];
	side: Theme;
	metaColor: string;
	/** Gray scale to use: the OLED one, the default dark one, or leave the page as it is. */
	grays: 'oled' | 'default' | null;
};

/** Everything the document needs for one setting. Pure, so the pre-paint script can be checked against it. */
export const themePlan = (raw: string | null | undefined, system: Theme): ThemePlan => {
	const side = effectiveThemeOf(raw, system);
	if (raw === 'oled-dark') {
		return { classes: ['dark'], side, metaColor: '#000000', grays: 'oled' };
	}
	if (raw === 'her') {
		return { classes: ['dark', 'her'], side, metaColor: '#983724', grays: 'default' };
	}
	if (raw === 'rose-pine' || raw === 'rose-pine dark') {
		return { classes: ['dark', 'rose-pine'], side, metaColor: '#171717', grays: 'default' };
	}
	if (raw === 'rose-pine-dawn' || raw === 'rose-pine-dawn light') {
		return { classes: ['light', 'rose-pine-dawn'], side, metaColor: '#ffffff', grays: null };
	}
	return {
		classes: [side],
		side,
		metaColor: side === 'dark' ? '#171717' : '#ffffff',
		grays: side === 'dark' ? 'default' : null
	};
};

const ALL_CLASSES = ['dark', 'light', 'her', 'rose-pine', 'rose-pine-dawn'];
const GRAYS = {
	oled: {
		'--color-gray-800': '#101010',
		'--color-gray-850': '#050505',
		'--color-gray-900': '#000000',
		'--color-gray-950': '#000000'
	},
	default: {
		'--color-gray-800': '#333',
		'--color-gray-850': '#262626',
		'--color-gray-900': '#171717',
		'--color-gray-950': '#0d0d0d'
	}
} as const;

/** Put the theme on the page: classes on <html>, the theme-color meta tag and the gray scale. */
export const applyThemeToDocument = (raw: string | null | undefined, system: Theme) => {
	const plan = themePlan(raw, system);
	const root = document.documentElement;
	for (const name of ALL_CLASSES) if (!plan.classes.includes(name)) root.classList.remove(name);
	for (const name of plan.classes) root.classList.add(name);
	if (plan.grays) {
		for (const [property, value] of Object.entries(GRAYS[plan.grays])) {
			root.style.setProperty(property, value);
		}
	}
	document.querySelector('meta[name="theme-color"]')?.setAttribute('content', plan.metaColor);
};

// ---- stores -----------------------------------------------------------------

/** The stored setting as the app uses it: `system`, `light`, `dark`, `oled-dark`, `her`, ... */
export const theme = writable<string>('system');
export const systemTheme = writable<Theme>('light');
/** The theme the page shows now. The logo and the Theme_Switch read it. */
export const effectiveTheme = derived([theme, systemTheme], ([setting, system]) =>
	effectiveThemeOf(setting, system)
);

/** `light` when matchMedia is missing (Design: Error Handling). */
export const readSystemTheme = (): Theme => {
	try {
		return globalThis.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
	} catch {
		return 'light';
	}
};

export const readStoredTheme = (): string | null => {
	try {
		return globalThis.localStorage?.getItem(THEME_STORAGE_KEY) ?? null;
	} catch {
		return null;
	}
};

const writeStoredTheme = (value: Theme | null) => {
	try {
		if (value === null) globalThis.localStorage?.removeItem(THEME_STORAGE_KEY);
		else globalThis.localStorage?.setItem(THEME_STORAGE_KEY, value);
	} catch {
		// The choice stays in memory for this session.
	}
};

/**
 * Load the stored setting and the system theme into the stores and follow the system theme.
 * While the setting has no side (no override), a system change re-applies the page at once.
 * Returns a function that stops listening.
 */
export const startThemeState = (): (() => void) => {
	theme.set(readStoredTheme() ?? 'system');
	systemTheme.set(readSystemTheme());
	const query = globalThis.matchMedia?.('(prefers-color-scheme: dark)');
	if (!query) return () => {};
	const onChange = () => {
		const system = readSystemTheme();
		systemTheme.set(system);
		if (themeSide(get(theme)) === null) applyThemeToDocument(get(theme), system);
	};
	query.addEventListener?.('change', onChange);
	return () => query.removeEventListener?.('change', onChange);
};

/** The header switch picked `next`: store only a difference from the system theme and apply it. */
export const selectTheme = (next: Theme) => {
	const system = readSystemTheme();
	systemTheme.set(system);
	const toStore = themeToStore(next, system);
	writeStoredTheme(toStore);
	theme.set(toStore ?? 'system');
	applyThemeToDocument(get(theme), system);
};

/** A choice made in the settings dialog (it may also pick an extra theme). */
export const setThemeSetting = (setting: string) => {
	theme.set(setting);
	try {
		globalThis.localStorage?.setItem(THEME_STORAGE_KEY, setting);
	} catch {
		// in-memory only
	}
	applyThemeToDocument(setting, readSystemTheme());
};

// ---- logo -------------------------------------------------------------------

/** Rocket logo files, served from the site's own static files. `light` is for light backgrounds. */
export const LOGO_FOR_THEME: Readonly<Record<Theme, string>> = {
	light: '/brand/rocket-logo-light.svg',
	dark: '/brand/rocket-logo-dark.svg'
};

/** The logo made for the background of `theme`. The same theme always gives the same file. */
export const logoForTheme = (theme: Theme): string => LOGO_FOR_THEME[theme];
