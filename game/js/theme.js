// Loaded before the page is drawn, so that it does not flash in the wrong colours.
// A classic script, because a module would run too late.
(() => {
	const key = "typing-game-theme";
	const root = document.documentElement;
	const system = matchMedia("(prefers-color-scheme: dark)");
	let chosen = null;
	try {
		chosen = localStorage.getItem(key);
	} catch {
		// Storage is blocked: follow the system.
	}

	const show = () => {
		const dark = chosen ? chosen === "dark" : system.matches;
		root.classList.toggle("dark", dark);
		const button = document.getElementById("theme");
		if (button) button.textContent = dark ? "Light theme" : "Dark theme";
	};

	show();
	system.addEventListener("change", show);
	document.addEventListener("DOMContentLoaded", () => {
		show();
		document.getElementById("theme").addEventListener("click", () => {
			chosen = root.classList.contains("dark") ? "light" : "dark";
			try {
				localStorage.setItem(key, chosen);
			} catch {
				// Storage is blocked: the choice lasts until the page is closed.
			}
			show();
		});
	});
})();
