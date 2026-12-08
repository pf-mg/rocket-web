// Rocket Web: single HTML sanitizer for user-controlled content (hardening spec, design section 7).
// Rule of order: convert markdown to HTML first, then call sanitizeHtml on the result.
import createDOMPurify from 'dompurify';

const URL_ATTRS = new Set(['href', 'src', 'xlink:href', 'action', 'formaction', 'data', 'poster']);

const NAMED_ENTITIES: Record<string, string> = {
	colon: ':',
	tab: '\t',
	newline: '\n',
	nbsp: '\u00a0',
	lpar: '(',
	rpar: ')',
	sol: '/',
	amp: '&',
	quot: '"',
	apos: "'",
	lt: '<',
	gt: '>'
};

const decodeEntities = (value: string): string =>
	value.replace(/&(?:#x([0-9a-f]+)|#(\d+)|([a-z][a-z0-9]*));?/gi, (match, hex, dec, name) => {
		try {
			if (hex) return String.fromCodePoint(parseInt(hex, 16));
			if (dec) return String.fromCodePoint(parseInt(dec, 10));
		} catch {
			return '';
		}
		const named = NAMED_ENTITIES[String(name).toLowerCase()];
		return named ?? match;
	});

/**
 * Returns the URL unchanged when it is safe to put in href/src/action, otherwise ''.
 * Allowed: http:, https:, mailto:, relative URLs and data:image/(png|jpeg|webp|gif).
 */
export const safeUrl = (url: unknown): string => {
	if (typeof url !== 'string') return '';
	// Browsers drop tabs, newlines and control characters inside the scheme, so compare without them.
	let normalized = decodeEntities(decodeEntities(url));
	normalized = normalized.replace(/[\u0000-\u0020\u007f-\u009f\u00ad\u200b-\u200f\u2028\u2029\ufeff]+/g, '').toLowerCase();

	const scheme = normalized.match(/^([a-z][a-z0-9+.-]*):/);
	if (!scheme) {
		// An undecoded entity that hides a scheme separator is not trusted as a relative URL.
		return /^[a-z][a-z0-9+.-]*&/.test(normalized) && normalized.includes(':') ? '' : url;
	}
	if (['http', 'https', 'mailto'].includes(scheme[1])) return url;
	if (/^data:image\/(png|jpeg|webp|gif)[;,]/.test(normalized)) return url;
	return '';
};

type PurifyInstance = ReturnType<typeof createDOMPurify>;

const FORBID_TAGS = ['script', 'iframe', 'object', 'embed', 'form', 'foreignobject', 'style', 'base', 'meta', 'link'];

/**
 * Builds an independent sanitizer. Pass a jsdom window outside the browser.
 * Hooks are installed on this instance only, so instances never affect each other
 * or the global DOMPurify.
 */
export const createSanitizer = (win?: any): ((html: string) => string) => {
	const purify: PurifyInstance = createDOMPurify(win ?? (globalThis as any).window);

	purify.addHook('uponSanitizeAttribute', (_node: any, data: any) => {
		const name = String(data.attrName).toLowerCase();
		if (name.startsWith('on') || name === 'style') {
			data.keepAttr = false;
			return;
		}
		if (URL_ATTRS.has(name) && safeUrl(data.attrValue) === '' ) {
			data.keepAttr = false;
		}
	});

	return (html: string): string =>
		purify.sanitize(String(html ?? ''), {
			FORBID_TAGS,
			FORBID_ATTR: ['style'],
			ALLOW_DATA_ATTR: false
		}) as string;
};

let defaultSanitizer: ((html: string) => string) | null = null;

/** Sanitizes HTML with the shared browser instance (created lazily on first use). */
export const sanitizeHtml = (html: string): string => {
	defaultSanitizer ??= createSanitizer();
	return defaultSanitizer(html);
};
