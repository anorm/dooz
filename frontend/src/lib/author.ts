// Who you are, until Dooz has users: a name in the dooz_author cookie, which
// the browser sends with every API request (the AuthorCookie security scheme
// in the API spec). It is asked for once and kept for a year.
const COOKIE = 'dooz_author';
const ONE_YEAR = 60 * 60 * 24 * 365;

export function rememberedAuthor(): string {
	for (const part of document.cookie.split('; ')) {
		const [name, ...value] = part.split('=');
		if (name !== COOKIE) continue;
		try {
			return decodeURIComponent(value.join('='));
		} catch {
			return '';
		}
	}
	return '';
}

export function rememberAuthor(name: string): void {
	// Percent-encoded, so that any name fits in a cookie.
	document.cookie = `${COOKIE}=${encodeURIComponent(name)}; path=/; max-age=${ONE_YEAR}; SameSite=Lax`;
}
