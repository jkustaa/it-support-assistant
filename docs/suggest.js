"use strict";
// Searches only bundled public articles. Drafts never leave the browser here.
function bundledMatches(raw) {
  const q = raw
    .toLowerCase()
    .trim()
    .replace(/\s+/g, " ")
    .replace(/[.!?]+$/, "");
  const words = new Set(q.match(/[\p{L}\d]+/gu) || []);
  for (const word of [...words])
    if (Object.hasOwn(catalog.aliases, word)) words.add(catalog.aliases[word]);
  for (const [phrase, term] of Object.entries(catalog.phrases))
    if (q.includes(phrase)) words.add(term);
  const hits = catalog.articles
    .filter(
      ([, title, keys]) =>
        title.toLowerCase() === q || keys.split(" ").some((k) => words.has(k)),
    )
    .sort(
      ([a], [b]) =>
        Number(["KB-012", "KB-013"].includes(b)) -
        Number(["KB-012", "KB-013"].includes(a)),
    );

  return hits;
}
function watchDraft(input, excluded, enabled) {
  const box = document.getElementById("suggestion");
  const reset = () => {
    box.hidden = true;
    box.replaceChildren();
  };
  input.addEventListener("input", () => {
    reset();
    if (!enabled()) return;
    const hits = bundledMatches(input.value).filter(
      ([id]) => !excluded.has(id),
    );
    for (const [id, title, , body] of hits.slice(0, 2)) {
      const heading = document.createElement("strong");
      heading.textContent = id + " · " + title;
      const desc = document.createElement("p");
      desc.textContent = body;
      box.append(heading, desc);
      box.hidden = false;
    }
  });
  return reset;
}
