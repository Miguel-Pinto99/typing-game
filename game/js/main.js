// The screens: settings, the game in play and its results.
import {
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
	recordBest,
	secondsPerLetter,
	wordsOf,
} from "./rules.js";
import { read, write } from "./storage.js";

const BESTS_KEY = "typing-game-bests";
const PROGRESS_MS = 500;
// Long enough that the last keys of a game cannot start the next one.
const ENTER_GUARD_MS = 800;

const $ = (id) => document.getElementById(id);
const form = $("settings-form");
const input = $("answer");

let lists;
let phase = "settings";
let game = null;
let timer = null;
let reported = 0;
let shownAt = 0;

const settings = () => {
	const data = new FormData(form);
	const mode = data.get("mode");
	const difficulty = data.get("difficulty");
	const duration = Number(data.get("duration"));
	// A browser can restore a form, so check what comes out of it.
	return {
		mode: MODES.includes(mode) ? mode : "words",
		difficulty: DIFFICULTIES.includes(difficulty) ? difficulty : "Easy",
		duration: DURATIONS.includes(duration) ? duration : 30,
	};
};

const currentKey = () => {
	const { mode, difficulty, duration } = settings();
	return bestKey(mode, difficulty, duration);
};

function showBest() {
	const best = loadBests(read(BESTS_KEY))[currentKey()];
	const text = best
		? `Personal best: ${best.wpm} WPM, ${best.accuracy}% accuracy`
		: "No personal best yet for these settings";
	$("best").textContent = text;
	$("result-best").textContent = text;
}

function show(screen) {
	phase = screen;
	shownAt = performance.now();
	$("settings").hidden = screen !== "settings";
	$("play").hidden = screen !== "playing";
	$("results").hidden = screen !== "finished";
}

function stop() {
	clearInterval(timer);
	game = null;
}

function span(className, text) {
	const element = document.createElement("span");
	element.className = className;
	element.textContent = text;
	return element;
}

function drawPrompt() {
	const { target, typed } = game;
	const letters = (start, end) =>
		[...target.slice(start, end)].map((letter, offset) => {
			const i = start + offset;
			let state = "todo";
			if (i < typed.length) state = typed[i] === letter ? "right" : "wrong";
			else if (i === typed.length) state = "current";
			return span(`letter ${state}`, letter);
		});

	// Each word is kept in one piece, so that lines break between words.
	const nodes = [];
	let cursor = 0;
	for (const { start, end } of wordsOf(target)) {
		if (start > cursor) nodes.push(...letters(cursor, start));
		const word = span("word", "");
		word.append(...letters(start, end));
		nodes.push(word);
		cursor = end;
	}

	const prompt = $("prompt");
	const sentences = target.includes(" ");
	prompt.replaceChildren(...nodes);
	prompt.classList.toggle("sentence", sentences);
	prompt.dataset.prompt = target;
	// Set only on change, so that a screen reader reads each text once.
	if ($("prompt-text").textContent !== target) {
		$("prompt-text").textContent = target;
	}
	input.value = typed;
	input.maxLength = target.length;
	input.placeholder = sentences ? "Type the sentence" : "Type the word";
	input.ariaLabel = sentences
		? "Type the sentence shown"
		: "Type the word shown";
	$("live-words").textContent = game.words.length;
	drawHint();
}

function drawHint() {
	let hint = `Next: ${game.next}`;
	if (!game.started) hint = "The clock starts with your first key";
	if (document.activeElement !== input) hint = "Tap or click the box to type";
	$("hint").textContent = hint;
}

function drawScore(now) {
	const { wpm, accuracy } = game.score(now);
	$("live-wpm").textContent = wpm;
	$("live-accuracy").textContent = formatAccuracy(accuracy);
}

function drawClock(now) {
	const left = game.duration - game.elapsed(now) / 1000;
	$("time-left").textContent = `${Math.ceil(left)}s`;
	$("progress").max = game.duration;
	$("progress").value = game.duration - left;
}

function tick() {
	if (!game?.started) return;
	const now = performance.now();
	if (game.isOver(now)) {
		finish();
		return;
	}
	drawClock(now);
	if (now - reported >= PROGRESS_MS) {
		reported = now;
		drawScore(now);
	}
}

function start() {
	stop();
	const { mode, difficulty, duration } = settings();
	const prompts = makePrompts(lists[mode][difficulty], PROMPT_COUNTS[mode]);
	game = new Game(prompts, duration);
	reported = 0;
	show("playing");
	$("live-wpm").textContent = 0;
	$("live-accuracy").textContent = "-";
	drawClock(0);
	// Focus while still inside the click or key, or phones keep the keyboard shut.
	input.focus();
	drawPrompt();
	timer = setInterval(tick, 100);
}

function wordRows(list, words, time) {
	list.replaceChildren(
		...words.map((word) => {
			const row = document.createElement("li");
			row.append(span("", word.word), span("", time(word)));
			return row;
		}),
	);
}

function finish() {
	const { words, slowest, series, wpm, accuracy } = game.result();
	const stored = recordBest(read(BESTS_KEY), currentKey(), wpm, accuracy ?? 0);
	if (stored !== null) write(BESTS_KEY, stored);

	$("new-best").hidden = stored === null;
	$("final-wpm").textContent = wpm;
	$("final-accuracy").textContent = formatAccuracy(accuracy);
	$("final-words").textContent = words.length;
	showBest();
	$("chart-line").setAttribute("d", chartPath(series));
	$("chart-top").textContent = `${Math.max(0, ...series)} WPM`;
	$("chart-end").textContent = `${game.duration}s`;
	wordRows(
		$("slowest"),
		slowest,
		(word) => `${formatSeconds(secondsPerLetter(word))} per letter`,
	);
	wordRows($("all-words"), words, (word) => formatSeconds(word.seconds));
	$("word-lists").hidden = words.length === 0;
	$("no-words").hidden = words.length > 0;
	$("all-words").closest("details").open = false;

	stop();
	show("finished");
	$("results").focus({ preventScroll: true });
	window.scrollTo(0, 0);
}

function showSettings() {
	stop();
	show("settings");
	showBest();
	$("start").focus({ preventScroll: true });
}

input.addEventListener("input", () => {
	if (!game) return;
	const now = performance.now();
	game.type(input.value, now);
	if (game.isOver(now)) {
		finish();
		return;
	}
	drawPrompt();
});
input.addEventListener("keydown", (event) => {
	// Editing stays at the end of the text, so keys are counted once.
	if (["ArrowLeft", "ArrowUp", "Home"].includes(event.key)) {
		event.preventDefault();
	}
});
for (const type of ["paste", "drop"]) {
	input.addEventListener(type, (event) => event.preventDefault());
}
for (const type of ["focus", "blur"]) {
	input.addEventListener(type, () => game && drawHint());
}
$("typing").addEventListener("click", () => input.focus());

form.addEventListener("submit", (event) => {
	event.preventDefault();
	start();
});
form.addEventListener("change", showBest);
// Another tab may have set a new best.
window.addEventListener("storage", showBest);
$("restart").addEventListener("click", start);
$("again").addEventListener("click", start);
for (const button of document.querySelectorAll("[data-settings]")) {
	button.addEventListener("click", showSettings);
}

window.addEventListener("keydown", (event) => {
	if (event.repeat || phase === "settings") return;
	if (event.key === "Escape") {
		start();
	} else if (
		event.key === "Enter" &&
		phase === "finished" &&
		// Buttons and links already act on Enter, so only act elsewhere.
		!event.target.closest("button, a, summary") &&
		performance.now() - shownAt > ENTER_GUARD_MS
	) {
		event.preventDefault();
		start();
	}
});

async function load(name) {
	const response = await fetch(
		new URL(`../data/${name}.json`, import.meta.url),
	);
	if (!response.ok) throw new Error(`${name}: ${response.status}`);
	return response.json();
}

try {
	const [words, sentences] = await Promise.all([
		load("words"),
		load("sentences"),
	]);
	lists = { words, sentences };
	$("start").disabled = false;
	showSettings();
} catch (error) {
	$("load-error").hidden = false;
	throw error;
}
