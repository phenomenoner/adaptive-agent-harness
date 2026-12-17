"use strict";

const byId = (id) => document.getElementById(id);
const menu = byId("languages");

menu.addEventListener("toggle", () => {
  if (!menu.open) return;
  for (const link of menu.querySelectorAll("a")) link.hash = location.hash;
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menu.open) {
    menu.open = false;
    menu.querySelector("summary").focus();
  }
});

for (const type of ["click", "focusin"]) {
  document.addEventListener(type, (event) => {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
}

const numbers = new Intl.NumberFormat(document.documentElement.lang);
const form = byId("lookup");
const needle = byId("needle");
let log;

// Match the input in examples/recall.py. Only materialize the first matching line.
function search() {
  if (!needle.value) return;
  log ??= "ok\n".repeat(400_000) + "refund=42";
  const term = needle.value;
  let matches = 0;
  let first = 0;
  let record = "";
  for (let hit = log.indexOf(term); hit !== -1;) {
    const end = log.indexOf("\n", hit);
    if (matches === 0) {
      const start = log.lastIndexOf("\n", hit) + 1;
      record = log.slice(start, end === -1 ? log.length : end);
      first = 1;
      for (let i = 0; i < start; i++) {
        if (log[i] === "\n") first++;
      }
    }
    matches++;
    if (end === -1) break;
    hit = log.indexOf(term, end + 1);
  }

  byId("count").textContent = numbers.format(matches);
  byId("offset").textContent = matches ? "#" + numbers.format(first) : "—";
  const result = byId("hit");
  result.hidden = !matches;
  byId("missing").hidden = matches > 0;
  if (matches) {
    const index = record.indexOf(term);
    const highlight = document.createElement("mark");
    highlight.textContent = term;
    result.replaceChildren(record.slice(0, index), highlight, record.slice(index + term.length));
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  search();
});

for (const button of form.querySelectorAll(".presets button")) {
  button.addEventListener("click", () => {
    needle.value = button.textContent;
    search();
  });
}

form.hidden = false;
byId("offset").textContent = "#" + numbers.format(400001);

const copy = byId("copy");
let resetLabel;
copy.addEventListener("click", async () => {
  const code = byId("commands");
  const label = copy.querySelector("span");
  const manual = document.querySelector(".manual");
  clearTimeout(resetLabel);
  try {
    await navigator.clipboard.writeText(code.textContent);
    manual.hidden = true;
    label.textContent = copy.dataset.copied;
    resetLabel = setTimeout(() => { label.textContent = copy.dataset.copy; }, 2400);
  } catch {
    label.textContent = copy.dataset.copy;
    const range = document.createRange();
    range.selectNodeContents(code);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    manual.hidden = false;
  }
});
copy.hidden = false;
