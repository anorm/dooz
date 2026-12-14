// The project the Issues view shows when opened from the main navigation:
// the one the user last looked at, remembered across visits.
const STORAGE_KEY = 'dooz.currentProject';

export function rememberProject(key: string): void {
	localStorage.setItem(STORAGE_KEY, key);
}

export function rememberedProject(): string | null {
	return localStorage.getItem(STORAGE_KEY);
}

export function forgetProject(key: string): void {
	if (rememberedProject() === key) localStorage.removeItem(STORAGE_KEY);
}
