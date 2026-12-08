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
