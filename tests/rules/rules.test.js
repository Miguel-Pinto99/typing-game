import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import {
	accuracy,
	bestKey,
	chartPath,
	DIFFICULTIES,
	DURATIONS,
	formatAccuracy,
	formatSeconds,
	Game,
	loadBests,
	MODES,
	makePrompts,
	PROMPT_COUNTS,
	pickText,
	recordBest,
	slowestWords,
	wordsPerMinute,
	wpmSeries,
} from "../../game/js/rules.js";

const lists = Object.fromEntries(
	MODES.map((mode) => [
		mode,
		JSON.parse(
			readFileSync(
				new URL(`../../game/data/${mode}.json`, import.meta.url),
				"utf8",
			),
		),
	]),
);

// Type a text one key at a time, a tenth of a second apart.
function typeText(game, text, now = 1000) {
	for (let i = 1; i <= text.length; i += 1) {
		game.type(game.typed + text[i - 1], now + (i - 1) * 100);
	}
}

test("the settings on offer", () => {
	assert.deepEqual(DIFFICULTIES, ["Easy", "Medium", "Hard"]);
	assert.deepEqual(DURATIONS, [10, 30, 60, 90, 120]);
});

test("every list has texts for every difficulty", () => {
	for (const mode of MODES) {
		assert.deepEqual(Object.keys(lists[mode]), DIFFICULTIES);
		for (const difficulty of DIFFICULTIES) {
			assert.ok(lists[mode][difficulty].length > 1);
		}
	}
});

test("sentences use only keys that every keyboard has", () => {
	for (const sentence of Object.values(lists.sentences).flat()) {
		assert.match(sentence, /^[\x20-\x7e]+$/);
		assert.doesNotMatch(sentence, /['"]|^ | $| {2}/);
	}
});

test("prompts come from the pool without repeating in a row", () => {
	for (const mode of MODES) {
		for (const difficulty of DIFFICULTIES) {
			const pool = lists[mode][difficulty];
			const prompts = makePrompts(pool, PROMPT_COUNTS[mode]);
			assert.equal(prompts.length, PROMPT_COUNTS[mode]);
			assert.ok(prompts.every((text) => pool.includes(text)));
			assert.ok(prompts.every((text, i) => text !== prompts[i - 1]));
		}
	}
});

test("the previous text is skipped", () => {
	assert.equal(
		pickText(["a", "b"], "a", () => 0),
		"b",
	);
});

test("words per minute", () => {
	// 5 correct characters are one word; under a second counts as one second.
	const cases = [
		[0, 30, 0],
		[250, 60, 50],
		[100, 30, 40],
		[13, 10, 16],
		[5, 0.1, 60],
		// Halves go to the even number.
		[5, 24, 2],
		[35, 120, 4],
	];
	for (const [chars, seconds, wpm] of cases) {
		assert.equal(wordsPerMinute(chars, seconds), wpm, `${chars}, ${seconds}`);
	}
});

test("accuracy only shows 100 without mistakes", () => {
	assert.equal(accuracy(0, 0), null);
	assert.equal(accuracy(0, 4), 0);
	assert.equal(accuracy(10, 10), 100);
	assert.equal(accuracy(199, 200), 99);
	assert.equal(formatAccuracy(null), "-");
	assert.equal(formatAccuracy(99), "99%");
});

test("the WPM series is the average at the end of each second", () => {
	assert.deepEqual(wpmSeries([5, 10, 10]), [60, 60, 40]);
	assert.deepEqual(wpmSeries([]), []);
});

test("slowest words are ordered by time per letter", () => {
	const words = [
		{ word: "cat", seconds: 0.6 },
		{ word: "umbrella", seconds: 1.2 },
		{ word: "ox", seconds: 0.8 },
	];
	assert.deepEqual(
		slowestWords(words, 2).map((item) => item.word),
		["ox", "cat"],
	);
	assert.equal(words[0].word, "cat");
});

test("chart path", () => {
	assert.equal(chartPath([]), "");
	assert.equal(chartPath([0, 0]), "M0.0 160.0 L600.0 160.0");
	assert.equal(chartPath([10]), "M0.0 0.0 L600.0 0.0");
	assert.equal(chartPath([0, 5, 10]), "M0.0 160.0 L300.0 80.0 L600.0 0.0");
});

test("times keep whole minutes in seconds", () => {
	assert.equal(formatSeconds(75.5), "75.50s");
});

describe("personal bests", () => {
	test("missing or damaged storage reads as none", () => {
		for (const stored of [null, "", "{}", "{broken", "[1]", '{"k": 3}']) {
			assert.deepEqual(loadBests(stored), {});
		}
	});

	test("one best is kept per setting", () => {
		const key = bestKey("words", "Easy", 10);
		assert.equal(key, "words|Easy|10");
		const first = recordBest(null, key, 30, 90);
		assert.equal(recordBest(first, key, 30, 100), null);
		assert.equal(recordBest(first, key, 29, 100), null);
		const second = recordBest(first, "words|Hard|10", 12, 80);
		assert.deepEqual(loadBests(second), {
			[key]: { wpm: 30, accuracy: 90 },
			"words|Hard|10": { wpm: 12, accuracy: 80 },
		});
	});

	test("a game without a correct key is not a best", () => {
		assert.equal(recordBest("{}", "words|Easy|10", 0, 0), null);
	});
});

describe("a game", () => {
	test("has not started until the first key", () => {
		const game = new Game(["cat", "dog"], 10);
		game.type("", 500);
		game.type(" ", 600);
		assert.equal(game.started, false);
		assert.equal(game.elapsed(9000), 0);
		assert.equal(game.isOver(99_000), false);
	});

	test("moves on when the text is typed exactly, and times each word", () => {
		const game = new Game(["cat", "dog"], 10);
		typeText(game, "ca");
		assert.equal(game.target, "cat");
		assert.equal(game.next, "dog");
		game.type("cat", 1600);
		assert.equal(game.target, "dog");
		assert.equal(game.typed, "");
		assert.equal(game.correctChars, 3);
		assert.deepEqual(game.words, [{ word: "cat", seconds: 0.6 }]);
		game.type(" ", 1700);
		assert.equal(game.keys, 3);
	});

	test("counts a mistake even after it is erased", () => {
		const game = new Game(["cat", "dog"], 10);
		typeText(game, "x");
		game.type("", 1100);
		typeText(game, "cat", 1200);
		assert.equal(game.keys, 4);
		assert.equal(game.correctKeys, 3);
		assert.equal(game.score(2000).accuracy, 75);
	});

	test("only the correct start of a text scores", () => {
		const game = new Game(["cat", "dog"], 10);
		typeText(game, "cxt");
		assert.equal(game.correctChars, 1);
		assert.equal(game.target, "cat");
	});

	test("cannot type past the end of the text", () => {
		const game = new Game(["cat"], 10);
		game.type("cab-and-more", 1000);
		assert.equal(game.typed, "cab");
	});

	test("counts each word of a sentence once", () => {
		const game = new Game(["a cat", "dog"], 10);
		typeText(game, "a ");
		game.type("a", 1300);
		typeText(game, " cat", 1400);
		assert.deepEqual(
			game.words.map((item) => item.word),
			["a", "cat"],
		);
		assert.equal(game.target, "dog");
	});

	test("ignores keys after the time is up", () => {
		const game = new Game(["cat", "dog"], 10);
		typeText(game, "c");
		game.type("ca", 11_000);
		assert.equal(game.typed, "c");
		assert.equal(game.keys, 1);
		assert.equal(game.isOver(11_000), true);
		assert.equal(game.elapsed(50_000), 10_000);
	});

	test("gives the results of the whole duration", () => {
		const game = new Game(["hello", "dog"], 10);
		typeText(game, "hello");
		const result = game.result();
		assert.equal(result.wpm, 6);
		assert.equal(result.accuracy, 100);
		assert.equal(result.series.length, 10);
		assert.equal(result.series[0], 60);
		assert.equal(result.series.at(-1), 6);
		assert.deepEqual(result.slowest, result.words);
	});
});
