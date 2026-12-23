// Game rules, with no access to the page, so they can be tested on their own.
//
// Scoring is defined here and nowhere else:
// - correct characters: every character of the words or sentences finished, plus
//   the correct start of the one being typed;
// - WPM: correct characters / 5 / minutes since the first key (5 characters count
//   as one word, the usual convention);
// - accuracy: keys that matched the text / keys typed, as a percentage rounded
//   down. A mistake still counts after it is erased. Backspace is not a key typed.

export const DIFFICULTIES = ["Easy", "Medium", "Hard"];
export const DURATIONS = [10, 30, 60, 90, 120];
export const MODES = ["words", "sentences"];

export const CHARS_PER_WORD = 5;
// More than anyone can type in the longest game, so a game never runs out.
export const PROMPT_COUNTS = { words: 500, sentences: 80 };
export const SLOWEST_COUNT = 5;

export function pickText(pool, previous = "", random = Math.random) {
	// Skip the previous text, so a finished one does not look ignored.
	const choices = pool.filter((text) => text !== previous);
	return choices[Math.floor(random() * choices.length)];
}

// The words or sentences of one game, in the order they are shown.
export function makePrompts(pool, count, random = Math.random) {
	const prompts = [];
	let previous = "";
	for (let i = 0; i < count; i += 1) {
		previous = pickText(pool, previous, random);
		prompts.push(previous);
	}
	return prompts;
}

// Halves go to the even number, so two equally distant scores do not both go up.
function round(value) {
	const nearest = Math.round(value);
	return nearest - value === 0.5 && nearest % 2 !== 0 ? nearest - 1 : nearest;
}

export function wordsPerMinute(correctChars, seconds) {
	// Count at least one second, so the first keys do not show absurd speeds.
	const minutes = Math.max(seconds, 1) / 60;
	return round(correctChars / CHARS_PER_WORD / minutes);
}

// The accuracy in percent, or null when nothing was typed.
export function accuracy(correctKeys, keys) {
	return keys ? Math.floor((100 * correctKeys) / keys) : null;
}

export function formatAccuracy(percent) {
	return percent === null ? "-" : `${percent}%`;
}

// The WPM reached at the end of each second of a game.
export function wpmSeries(correctCharsBySecond) {
	return correctCharsBySecond.map((chars, i) => wordsPerMinute(chars, i + 1));
}

export function secondsPerLetter({ word, seconds }) {
	return seconds / word.length;
}

// The words that took the most time per letter, slowest first.
export function slowestWords(timedWords, count = SLOWEST_COUNT) {
	return [...timedWords]
		.sort((a, b) => secondsPerLetter(b) - secondsPerLetter(a))
		.slice(0, count);
}

export function formatSeconds(seconds) {
	return `${seconds.toFixed(2)}s`;
}

// The SVG path of a line through the values, from zero at the bottom.
export function chartPath(values, width = 600, height = 160) {
	if (!values.length) return "";
	const top = Math.max(...values, 1);
	// A single value is drawn as a flat line, because one point shows nothing.
	const points = values.length === 1 ? [values[0], values[0]] : values;
	const step = width / (points.length - 1);
	return `M${points
		.map((value, i) => {
			const y = height - (value / top) * height;
			return `${(i * step).toFixed(1)} ${y.toFixed(1)}`;
		})
		.join(" L")}`;
}

export function bestKey(mode, difficulty, duration) {
	return `${mode}|${difficulty}|${duration}`;
}

// The personal bests kept by the browser, dropping anything damaged.
export function loadBests(stored) {
	let data;
	try {
		data = JSON.parse(stored);
	} catch {
		return {};
	}
	if (!data || typeof data !== "object" || Array.isArray(data)) return {};
	const isScore = (value) => Number.isFinite(value) && value >= 0;
	return Object.fromEntries(
		Object.entries(data)
			.filter(([, best]) => isScore(best?.wpm) && isScore(best?.accuracy))
			.map(([key, { wpm, accuracy }]) => [key, { wpm, accuracy }]),
	);
}

// The new text to store if this game beat the best, else null.
export function recordBest(stored, key, wpm, percent) {
	const bests = loadBests(stored);
	if (wpm <= (bests[key]?.wpm ?? 0)) return null;
	bests[key] = { wpm, accuracy: percent };
	return JSON.stringify(bests);
}

export function wordsOf(text) {
	return [...text.matchAll(/\S+/g)].map((match) => ({
		word: match[0],
		start: match.index,
		end: match.index + match[0].length,
	}));
}

function correctStart(typed, target) {
	let length = 0;
	while (length < typed.length && typed[length] === target[length]) length += 1;
	return length;
}

// One game: what was typed and when. Times are in milliseconds, from any clock
// that only goes forward.
export class Game {
	#finishedChars = 0;
	#start = null;
	#wordStart = null;
	#wordNumber = 0;
	#timeline = [];

	constructor(prompts, duration) {
		this.prompts = prompts;
		this.duration = duration;
		this.index = 0;
		this.typed = "";
		this.keys = 0;
		this.correctKeys = 0;
		this.words = [];
	}

	get target() {
		return this.prompts[this.index];
	}

	get next() {
		return this.prompts[(this.index + 1) % this.prompts.length];
	}

	get started() {
		return this.#start !== null;
	}

	get correctChars() {
		return this.#finishedChars + correctStart(this.typed, this.target);
	}

	elapsed(now) {
		if (!this.started) return 0;
		return Math.min(now - this.#start, this.duration * 1000);
	}

	isOver(now) {
		return this.started && now - this.#start >= this.duration * 1000;
	}

	// Note the score at the end of every second that has passed, for the chart.
	#fillTimeline(now) {
		const seconds = Math.floor(this.elapsed(now) / 1000);
		while (this.#timeline.length < seconds) {
			this.#timeline.push(this.correctChars);
		}
	}

	// Take the new content of the input box.
	type(text, now) {
		const target = this.target;
		let value = text.slice(0, target.length);
		// A space typed out of habit after a word is not a mistake.
		if (this.typed === "") value = value.trimStart();
		if (!this.started) {
			if (value === "") return;
			this.#start = this.#wordStart = now;
		}
		this.#fillTimeline(now);
		if (this.isOver(now)) return;

		let kept = 0;
		while (kept < this.typed.length && value[kept] === this.typed[kept]) {
			kept += 1;
		}
		for (let i = kept; i < value.length; i += 1) {
			this.keys += 1;
			if (value[i] === target[i]) this.correctKeys += 1;
		}
		this.typed = value;

		const words = wordsOf(target);
		while (
			this.#wordNumber < words.length &&
			value.startsWith(target.slice(0, words[this.#wordNumber].end))
		) {
			this.words.push({
				word: words[this.#wordNumber].word,
				seconds: Math.round(now - this.#wordStart) / 1000,
			});
			this.#wordStart = now;
			this.#wordNumber += 1;
		}
		if (value === target) {
			this.#finishedChars += target.length;
			this.index = (this.index + 1) % this.prompts.length;
			this.typed = "";
			this.#wordNumber = 0;
		}
	}

	// The scores as they stand.
	score(now) {
		return {
			wpm: wordsPerMinute(this.correctChars, this.elapsed(now) / 1000),
			accuracy: accuracy(this.correctKeys, this.keys),
		};
	}

	// The scores of a game whose time is up.
	result() {
		const end = this.#start + this.duration * 1000;
		this.#fillTimeline(end);
		const series = wpmSeries(this.#timeline);
		return {
			...this.score(end),
			words: this.words,
			slowest: slowestWords(this.words),
			series,
		};
	}
}
