"use strict";
const el = (id) => document.getElementById(id);
const methods = {
  keyword: "Sanahaku",
  vector: "Vektorihaku",
  hybrid: "Yhdistelmähaku",
};
const label = (x) =>
  ({ "?": "Tarkennus", "-": "Ohjaus tukeen", "!": "Tekninen virhe" })[x] || x;
function add(parent, tag, value) {
  const node = document.createElement(tag);
  if (value != null) node.textContent = value;
  parent.append(node);
  return node;
}
function metric(root, name, value) {
  const row = add(root, "div");
  row.className = "metric";
  add(row, "span", name);
  return add(row, "b", value);
}
function format(ms) {
  return ms < 1000
    ? ms.toLocaleString("fi-FI", { maximumFractionDigits: 2 }) + " ms"
    : (ms / 1000).toLocaleString("fi-FI", { maximumFractionDigits: 2 }) + " s";
}
function draw() {
  const first = el("run").value === "before",
    filter = el("type").value;
  const rows = (first ? baseline : results).filter(
    (r) =>
      filter === "all" ||
      (filter === "guide"
        ? r.expected.startsWith("KB-")
        : filter === r.expected),
  );
  el("note").textContent = first
    ? "Odotukset lukittiin ennen hakujen suorittamista."
    : "Samat kysymykset tunnettiin jo korjausten aikana. Uusinta mittaa korjausten vaikutusta.";
  const cards = el("cards"),
    cases = el("cases");
  cards.replaceChildren();
  cases.replaceChildren();
  for (const [key, name] of Object.entries(methods)) {
    const box = add(cards, "article");
    const count = (fn) => rows.filter((r) => fn(r[key][0], r.expected)).length;
    const n = count((a, e) => a === e);
    add(box, "h2", name);
    add(box, "strong", n + " / " + rows.length + " oikein");
    const bar = add(box, "progress");
    bar.max = rows.length;
    bar.value = n;
    bar.setAttribute("aria-label", name + " oikein");
    metric(
      box,
      "Oikeita ohjeita",
      count((a, e) => a.startsWith("KB-") && a === e),
    );
    metric(
      box,
      "Vääriä ohjeita",
      count((a, e) => a.startsWith("KB-") && a !== e),
    );
    metric(
      box,
      "Oikeita tarkennuksia",
      count((a, e) => a === "?" && a === e),
    );
    metric(
      box,
      "Aiheellisia ohjauksia",
      count((a, e) => a === "-" && a === e),
    );
    metric(
      box,
      "Turhia ohjauksia",
      count((a, e) => a === "-" && a !== e),
    );
    metric(
      box,
      "Teknisiä virheitä",
      count((a) => a === "!"),
    );
    const t = rows.map((r) => r[key][1]).sort((a, b) => a - b);
    metric(
      box,
      "Mediaaniaika",
      format(
        (t[Math.floor((t.length - 1) / 2)] + t[Math.floor(t.length / 2)]) / 2,
      ),
    );
  }
  for (const r of rows) {
    const misses = Object.keys(methods).filter(
      (k) => r[k][0] !== r.expected,
    ).length;
    if (el("miss").checked && !misses) continue;
    const d = add(cases, "details"),
      s = add(d, "summary");
    add(s, "span", r.query);
    add(s, "b", 3 - misses + "/3 oikein").className = misses ? "bad" : "good";
    metric(d, "Odotettu", label(r.expected));
    for (const [k, name] of Object.entries(methods)) {
      const [actual, time] = r[k];
      metric(d, name, label(actual) + " · " + format(time)).className =
        actual === r.expected ? "good" : "bad";
    }
  }
  if (!cases.childElementCount)
    add(cases, "p", "Ei poikkeamia tällä rajauksella.");
}
for (const id of ["type", "run", "miss"]) el(id).onchange = draw;
draw();
