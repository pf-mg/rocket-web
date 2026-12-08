// Rocket Web: small pure helpers used by the markdown, rich text and embed components
// (hardening spec, design section 7). Kept free of Svelte so they can be tested in node.
import { sanitizeHtml, safeUrl } from './rocketSanitize';

export type HtmlTokenRender =
	| { kind: 'html'; html: string }
	| { kind: 'source' }
	| { kind: 'text' };

/**
 * Decides how an inline/block `html` markdown token is rendered.
 * Every `html` value returned has gone through the sanitizer; raw token text is never returned as HTML.
 */
export const renderHtmlToken = (
	text: string,
	inline: boolean,
	sanitize: (html: string) => string = sanitizeHtml
): HtmlTokenRender => {
	const raw = String(text ?? '');
	const html = sanitize(raw);
	if (html && html.includes('<video')) return { kind: 'html', html };
	if (raw.includes('<source_id')) return { kind: 'source' };
	// Block level html that is not a video stays as visible text; inline html is sanitized markup.
	return inline ? { kind: 'html', html } : { kind: 'text' };
};

/** href for a markdown link or image. '' means unsafe: the component renders plain text instead. */
export const safeLinkHref = (href: unknown): string => safeUrl(href);

/** Sandbox attribute for embedded user content. Never contains allow-same-origin. */
export const embedSandbox = (allowForms = false): string =>
	allowForms ? 'allow-scripts allow-forms' : 'allow-scripts';

/** Sanitizes HTML that is about to be inserted into the rich text editor. */
export const sanitizeEditorContent = (
	content: unknown,
	sanitize: (html: string) => string = sanitizeHtml
): string => sanitize(typeof content === 'string' ? content : '');

/** Markdown to HTML pipeline for banners, model descriptions and notifications: convert first, then sanitize. */
export const renderMarkdownHtml = (
text: unknown,
parse: (markdown: string) => string | Promise<string>,
sanitize: (html: string) => string = sanitizeHtml
): string => sanitize(String(parse(typeof text === 'string' ? text : '') ?? ''));

/**
 * Image URL for avatars. Only same-origin relative paths, raster data: images and Gravatar
 * pass. Everything else (absolute URLs of other origins, javascript:, svg data) gives the fallback.
 */
export const safeImageSrc = (url: unknown, fallback = '/user.png'): string => {
if (typeof url !== 'string' || url === '') return fallback;
const clean = url.replace(/[\u0000-\u0020\u007f-\u009f]+/g, '');
if (clean.startsWith('https://www.gravatar.com/avatar/')) return url;
// '//host' and '/\host' are protocol-relative: they point at another origin.
if (/^\/(?![\/\\])/.test(clean) && safeUrl(url) !== '') return url;
if (/^data:image\/(png|jpeg|webp|gif)[;,]/i.test(clean) && safeUrl(url) !== '') return url;
return fallback;
};

/** Value for a CSS url('...') built from an avatar: never lets quotes or parentheses through. */
export const safeCssImageUrl = (url: unknown, fallback = '/static/favicon.png'): string =>
encodeURI(safeImageSrc(url, fallback)).replace(/['()]/g, (c) => `%${c.charCodeAt(0).toString(16)}`);

/** SVG text shown through an <img>: images never run scripts, so the SVG is not inserted as HTML. */
export const svgToImgSrc = (svg: unknown): string =>
`data:image/svg+xml;charset=utf-8,${encodeURIComponent(typeof svg === 'string' ? svg : '')}`;
