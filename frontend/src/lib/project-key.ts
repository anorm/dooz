/** The project key rule from the API spec (ProjectKey.yaml). */
export const KEY_PATTERN = /^[A-Z][A-Z0-9]{1,9}$/;
const MAX_LENGTH = 10;

// Letters that don't come apart into a base letter and an accent.
const SPELLED_OUT: Record<string, string> = {
	Æ: 'AE',
	Ø: 'O',
	Œ: 'OE',
	ẞ: 'SS',
	Þ: 'TH',
	Đ: 'D',
	Ł: 'L'
};

/**
 * A key suggested from a project name. A name of several words (separated
 * by spaces) gives its initials: "Kite Mobile" → KM, "Version 2 Tools" →
 * V2T. A single word gives the word, up to 10 characters: "Dooz" → DOOZ.
 * Accents are dropped (Ærlig → AERLIG), and the key starts with a letter.
 * If the key is taken, a number is added (KM2). Returns '' when the name
 * gives no valid key.
 */
export function suggestKey(name: string, taken: Iterable<string> = []): string {
	const words = name
		.toUpperCase() // also turns ß into SS
		.replace(/[ÆØŒẞÞĐŁ]/g, (c) => SPELLED_OUT[c])
		.normalize('NFD')
		.replace(/[\u0300-\u036f]/g, '')
		.split(/\s+/)
		.map((word) => word.replace(/[^A-Z0-9]/g, ''))
		.filter(Boolean);
	const startWithLetter = (key: string) => key.replace(/^[0-9]+/, '').slice(0, MAX_LENGTH);

	let base = words.length > 1 ? startWithLetter(words.map((w) => w[0]).join('')) : '';
	// One word, or too few initials: the first word, with the next ones
	// added if it is shorter than two letters.
	if (base.length < 2) {
		base = '';
		for (const word of words) {
			base = startWithLetter(base + word);
			if (base.length >= 2) break;
		}
	}
	if (!KEY_PATTERN.test(base)) return '';

	const used = new Set(taken);
	if (!used.has(base)) return base;
	for (let n = 2; ; n++) {
		const suffix = String(n);
		const key = base.slice(0, MAX_LENGTH - suffix.length) + suffix;
		if (!used.has(key)) return key;
	}
}
