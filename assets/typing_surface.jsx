// The part of the game that must react to every key without waiting for the
// server: the clock, the coloured letters and the input box. It only counts;
// the scores are worked out by the server (typing_game/game.py).
import { createElement as h, useEffect, useRef, useState } from "react";

const PROGRESS_MS = 500;
// Long enough that the last keys of a game cannot start the next one.
const ENTER_GUARD_MS = 800;

function wordsOf(text) {
  return [...text.matchAll(/\S+/g)].map((match) => ({
    word: match[0],
    start: match.index,
    end: match.index + match[0].length,
  }));
}

function correctPrefix(typed, target) {
  let length = 0;
  while (length < typed.length && typed[length] === target[length]) length += 1;
  return length;
}

function Game({ gameId, prompts, seconds, wpm, accuracy, onProgress, onFinish }) {
  const [view, setView] = useState({ index: 0, typed: "", done: 0 });
  const [left, setLeft] = useState(seconds);
  const [focused, setFocused] = useState(false);
  const input = useRef(null);
  const handlers = useRef({});
  handlers.current = { onProgress, onFinish };
  // Kept outside React state: it changes on every key and is read by the timer.
  const game = useRef({
    index: 0,
    typed: "",
    start: null,
    wordStart: null,
    wordNumber: 0,
    finishedChars: 0,
    keys: 0,
    correctKeys: 0,
    words: [],
    timeline: [],
    over: false,
    sent: 0,
  });

  const correctChars = () => {
    const g = game.current;
    return g.finishedChars + correctPrefix(g.typed, prompts[g.index]);
  };

  const report = () => ({
    gameId,
    correctChars: correctChars(),
    keys: game.current.keys,
    correctKeys: game.current.correctKeys,
  });

  // Note the score at the end of every second that has passed, for the chart.
  const fillTimeline = (elapsed) => {
    const g = game.current;
    while (g.timeline.length < Math.min(seconds, Math.floor(elapsed / 1000))) {
      g.timeline.push(correctChars());
    }
  };

  const tick = () => {
    const g = game.current;
    if (g.over || g.start === null) return;
    const now = performance.now();
    const elapsed = now - g.start;
    fillTimeline(elapsed);
    setLeft(Math.max(0, seconds - elapsed / 1000));
    if (elapsed >= seconds * 1000) {
      g.over = true;
      handlers.current.onFinish({ ...report(), words: g.words, timeline: g.timeline });
    } else if (now - g.sent >= PROGRESS_MS) {
      g.sent = now;
      handlers.current.onProgress({ ...report(), millis: Math.round(elapsed) });
    }
  };

  useEffect(() => {
    input.current.focus();
    const timer = setInterval(tick, 100);
    // Clearing it stops the clock of a game that was left or restarted.
    return () => clearInterval(timer);
  }, []);

  const onChange = (event) => {
    const g = game.current;
    const target = prompts[g.index];
    let value = event.target.value.slice(0, target.length);
    // A space typed out of habit after a word is not a mistake.
    if (g.typed === "" && value.startsWith(" ")) value = value.trimStart();
    const now = performance.now();
    if (g.start === null) {
      if (value === "") return;
      g.start = g.wordStart = now;
    }
    fillTimeline(now - g.start);
    if (now - g.start >= seconds * 1000) return tick();

    let kept = 0;
    while (kept < g.typed.length && value[kept] === g.typed[kept]) kept += 1;
    for (let i = kept; i < value.length; i += 1) {
      g.keys += 1;
      if (value[i] === target[i]) g.correctKeys += 1;
    }
    g.typed = value;

    const words = wordsOf(target);
    while (
      g.wordNumber < words.length &&
      value.startsWith(target.slice(0, words[g.wordNumber].end))
    ) {
      g.words.push([words[g.wordNumber].word, Math.round(now - g.wordStart)]);
      g.wordStart = now;
      g.wordNumber += 1;
    }
    if (value === target) {
      g.finishedChars += target.length;
      g.index = (g.index + 1) % prompts.length;
      g.typed = "";
      g.wordNumber = 0;
    }
    setView({ index: g.index, typed: g.typed, done: g.words.length });
  };

  const onKeyDown = (event) => {
    // Editing stays at the end of the text, so keys are counted once.
    if (["ArrowLeft", "ArrowUp", "Home"].includes(event.key)) event.preventDefault();
  };

  const target = prompts[view.index] ?? "";
  const letters = (start, end) =>
    [...target.slice(start, end)].map((letter, offset) => {
      const i = start + offset;
      let state = "todo";
      if (i < view.typed.length) state = view.typed[i] === letter ? "right" : "wrong";
      else if (i === view.typed.length) state = "current";
      return h("span", { key: i, className: `letter ${state}` }, letter);
    });
  const text = [];
  let cursor = 0;
  for (const { start, end } of wordsOf(target)) {
    if (start > cursor) text.push(...letters(cursor, start));
    text.push(h("span", { key: `w${start}`, className: "word" }, letters(start, end)));
    cursor = end;
  }

  const stat = (label, value, id) =>
    h(
      "div",
      { className: "stat" },
      h("dt", null, label),
      h("dd", { id }, value),
    );
  const waiting = game.current.start === null;
  const sentences = target.includes(" ");

  return h(
    "section",
    { className: "panel play", "aria-label": "Game" },
    h(
      "dl",
      { className: "stats" },
      stat("Time left", `${Math.ceil(left)}s`, "time-left"),
      stat("WPM", wpm, "live-wpm"),
      stat("Accuracy", accuracy, "live-accuracy"),
      stat("Words", view.done, "live-words"),
    ),
    h("progress", { max: seconds, value: seconds - left, "aria-label": "Time used" }),
    h(
      "div",
      { className: "typing", onClick: () => input.current.focus() },
      h(
        "p",
        {
          className: sentences ? "prompt sentence" : "prompt",
          "data-prompt": target,
          "aria-hidden": true,
        },
        text,
      ),
      h("p", { className: "sr-only", "aria-live": "polite" }, target),
      h("input", {
        ref: input,
        id: "answer",
        value: view.typed,
        maxLength: target.length,
        onChange,
        onKeyDown,
        onPaste: (event) => event.preventDefault(),
        onDrop: (event) => event.preventDefault(),
        onFocus: () => setFocused(true),
        onBlur: () => setFocused(false),
        placeholder: sentences ? "Type the sentence" : "Type the word",
        "aria-label": sentences ? "Type the sentence shown" : "Type the word shown",
        autoCapitalize: "none",
        autoComplete: "off",
        autoCorrect: "off",
        spellCheck: false,
      }),
      h(
        "p",
        { className: "hint" },
        !focused
          ? "Tap or click the box to type"
          : waiting
            ? "The clock starts with your first key"
            : `Next: ${prompts[(view.index + 1) % prompts.length]}`,
      ),
    ),
  );
}

export function TypingSurface(props) {
  // A new game id remounts the game, which clears its clock and counts.
  return h(Game, { key: props.gameId, ...props });
}

export function Keys({ focusId, focusKey, onEscape, onEnter }) {
  const handlers = useRef({});
  handlers.current = { onEscape, onEnter };

  useEffect(() => {
    if (focusId) document.getElementById(focusId)?.focus({ preventScroll: true });
    if (focusId) window.scrollTo(0, 0);
  }, [focusId, focusKey]);

  useEffect(() => {
    const since = performance.now();
    const listen = (event) => {
      if (event.repeat) return;
      if (event.key === "Escape") handlers.current.onEscape?.();
      // Buttons and links already act on Enter, so only act elsewhere.
      else if (
        event.key === "Enter" &&
        !event.target.closest("button, a, summary") &&
        performance.now() - since > ENTER_GUARD_MS
      ) {
        handlers.current.onEnter?.();
      }
    };
    window.addEventListener("keydown", listen);
    return () => window.removeEventListener("keydown", listen);
  }, []);

  return null;
}
