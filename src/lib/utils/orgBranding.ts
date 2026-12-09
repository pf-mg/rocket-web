// Optional organization branding (Org_Branding). Pure helpers, no imports, so they
// can be unit-tested in node. The display name is plain text: never render it with {@html}.

export type OrgSlide = { url: string; alt: string };
export type OrgBranding = {
	displayName: string | null;
	accent: { light: string | null; dark: string | null };
	logos: { light: string | null; dark: string | null };
	slides: OrgSlide[];
};

export const EMPTY_ORG_BRANDING: OrgBranding = {
	displayName: null,
	accent: { light: null, dark: null },
	logos: { light: null, dark: null },
	slides: []
};

export const GENERIC_SLIDE_ALT = 'Imagem institucional';
export const GENERIC_LOGO_ALT = 'Logotipo da organização';

const HEX_COLOR = /^#[0-9a-fA-F]{6}$/;

// Same-origin paths only ("/x"), never protocol-relative ("//host") or absolute URLs.
const sameOriginPath = (value: unknown): string | null =>
	typeof value === 'string' && /^\/(?!\/)[^\s\\]*$/.test(value) ? value : null;

const hexOrNull = (value: unknown): string | null =>
	typeof value === 'string' && HEX_COLOR.test(value) ? value.toLowerCase() : null;

/** Alt text of a slide, with a generic pt-BR fallback when the backend sent none. */
export const slideAlt = (alt: unknown): string =>
	typeof alt === 'string' && alt.trim() !== '' ? alt.trim() : GENERIC_SLIDE_ALT;

/** Validates the response of GET /api/v1/rocket/branding; anything odd falls back to "absent". */
export const parseOrgBranding = (data: any): OrgBranding => {
	if (!data || typeof data !== 'object') return EMPTY_ORG_BRANDING;
	const name = typeof data.display_name === 'string' ? data.display_name.trim() : '';
	return {
		displayName: name !== '' && name.length <= 60 ? name : null,
		accent: { light: hexOrNull(data.accent?.light), dark: hexOrNull(data.accent?.dark) },
		logos: { light: sameOriginPath(data.logos?.light), dark: sameOriginPath(data.logos?.dark) },
		slides: Array.isArray(data.slides)
			? data.slides
					.map((s: any) => ({ url: sameOriginPath(s?.url), alt: slideAlt(s?.alt) }))
					.filter((s: { url: string | null }) => s.url !== null)
			: []
	} as OrgBranding;
};

/** Logo for the active theme; when only one variant exists it is used for both themes. */
export const pickOrgLogo = (logos: OrgBranding['logos'], isDark: boolean): string | null =>
	(isDark ? logos.dark ?? logos.light : logos.light ?? logos.dark) ?? null;

/** "Rocket" alone, or "Rocket · <name>": the organization name only adds to the Rocket name. */
export const brandTitle = (displayName: string | null | undefined): string =>
	displayName ? `Rocket · ${displayName}` : 'Rocket';

export type SlidePlan = 'static' | 'once' | 'loop';

/** How the slideshow plays: reduced motion or a single image means one static slide. */
export const slidePlan = (count: number, reduceMotion: boolean, once: boolean): SlidePlan => {
	if (reduceMotion || count <= 1) return 'static';
	return once ? 'once' : 'loop';
};

/** Index of the slide shown while static: the last one in "once" mode (end state), else the first. */
export const staticSlideIndex = (count: number, once: boolean): number =>
	Math.max(once ? count - 1 : 0, 0);

/** CSS that overrides the Rocket accent per theme; only validated #rrggbb values get through. */
export const accentCss = (accent: OrgBranding['accent']): string => {
	const rules: string[] = [];
	if (accent.light && HEX_COLOR.test(accent.light))
		rules.push(`html:root:not(.dark){--rocket-accent:${accent.light}}`);
	if (accent.dark && HEX_COLOR.test(accent.dark)) rules.push(`html.dark{--rocket-accent:${accent.dark}}`);
	return rules.join('');
};
