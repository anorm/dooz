// Markdown (CommonMark) for issue descriptions. Raw HTML is shown as text,
// never run, and markdown-it refuses javascript: and similar links, so the
// output is safe to insert into the page.
import MarkdownIt from 'markdown-it';
import { API_BASE } from '#lib/api/client.ts';

const md = new MarkdownIt({
	html: false,
	linkify: true,
	// A single line break is a line break, as people expect when typing.
	breaks: true
});

const VIDEO = /\.(mp4|webm)$/i;

/**
 * The URL for the browser: blob URLs in the text are relative to the API
 * ("/blobs/…"), so they get the API's base. Other URLs are left as they are.
 */
export function browserUrl(url: string): string {
	return url.startsWith('/blobs/') ? API_BASE + url : url;
}

md.renderer.rules.image = (tokens, idx, options, env, self) => {
	const token = tokens[idx];
	const src = browserUrl(String(token.attrGet('src') ?? ''));
	const alt = self.renderInlineAsText(token.children ?? [], options, env);
	// An image link to a video file shows a player.
	if (VIDEO.test(src)) {
		const label = alt ? ` aria-label="${md.utils.escapeHtml(alt)}"` : '';
		return `<video src="${md.utils.escapeHtml(src)}" controls preload="metadata"${label}></video>`;
	}
	token.attrSet('src', src);
	token.attrSet('alt', alt);
	token.attrSet('loading', 'lazy');
	return self.renderToken(tokens, idx, options);
};

const renderLinkOpen =
	md.renderer.rules.link_open ??
	((tokens, idx, options, _env, self) => self.renderToken(tokens, idx, options));

md.renderer.rules.link_open = (tokens, idx, options, env, self) => {
	const token = tokens[idx];
	const href = browserUrl(String(token.attrGet('href') ?? ''));
	token.attrSet('href', href);
	// Links out of Dooz open in a new tab.
	if (/^https?:\/\//i.test(href)) {
		token.attrSet('target', '_blank');
		token.attrSet('rel', 'noopener noreferrer');
	}
	return renderLinkOpen(tokens, idx, options, env, self);
};

/** The HTML for a Markdown text. */
export function renderMarkdown(text: string): string {
	return md.render(text);
}
