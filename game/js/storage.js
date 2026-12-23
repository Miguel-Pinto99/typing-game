// The browser storage, which private windows and strict settings can block.
// Then values are kept only while the page stays open.
const memory = new Map();

export function read(key) {
	try {
		return localStorage.getItem(key) ?? memory.get(key) ?? null;
	} catch {
		return memory.get(key) ?? null;
	}
}

export function write(key, value) {
	memory.set(key, value);
	try {
		localStorage.setItem(key, value);
	} catch {
		// Blocked or full: the copy in memory is all there is.
	}
}
