const test = require("node:test"),
  assert = require("node:assert/strict"),
  fs = require("node:fs"),
  simulation = require("./docs/demo.js");
test("assignment, resolution, stale revision and fresh session", async () => {
  const api = simulation(),
    t = await api("/case", { id: 1048 });
  const update = {
    ...t,
    confirmed: true,
    state: "Työn alla",
    assigned: "Aino",
  };
  await api("/update", update);
  await assert.rejects(api("/update", update), /409/);
  await api("/update", {
    ...update,
    revision: 2,
    state: "Ratkaistu",
    note: "private",
    resolution: "fixed",
  });
  const r = await api("/case", { id: t.id });
  assert.equal(r.events.length, 3);
  assert.equal(r.events[0].note, "private");
  assert.ok(r.resolved_at);
  assert.equal((await simulation()("/case", { id: t.id })).state, "Uusi");
});
test("device registration and ticket linking", async () => {
  const api = simulation(),
    d = {
      tag: "LT-28",
      model: "Test",
      location: "Turku",
      status: "Varalla",
      confirmed: true,
    };
  await api("/asset", d);
  await assert.rejects(api("/asset", d), /409/);
  const t = await api("/save", {
    issue: "Test",
    confirmed: true,
    priority: "P3",
  });
  await api("/update", {
    ...(await api("/case", t)),
    device: d.tag,
    confirmed: true,
  });
  assert.equal((await api("/desk")).tickets[0].device, d.tag);
});
test("public file boundary", () => {
  assert.deepEqual(fs.readdirSync("docs").sort(), [
    ".nojekyll",
    "baseline.js",
    "catalog.js",
    "demo.css",
    "demo.js",
    "desk.css",
    "desk.js",
    "index.html",
    "language.js",
    "results.js",
    "suggest.js",
    "vertailu.css",
    "vertailu.html",
    "vertailu.js",
  ]);
  assert.match(
    fs.readFileSync("docs/index.html", "utf8"),
    /connect-src 'none'/,
  );
  assert.match(
    fs.readFileSync("docs/vertailu.html", "utf8"),
    /connect-src 'none'/,
  );
  for (const name of [
    "demo",
    "desk",
    "catalog",
    "suggest",
    "language",
    "vertailu",
    "results",
    "baseline",
  ])
    assert.doesNotMatch(
      fs.readFileSync("docs/" + name + ".js", "utf8"),
      /innerHTML|localStorage|sessionStorage|fetch\(|sendBeacon|XMLHttpRequest/,
    );
});
test("English guide coverage and stable identifiers", () => {
  const vm = require("node:vm");
  const source = fs.readFileSync("docs/language.js", "utf8");
  const context = { URLSearchParams, location: { search: "?lang=en" } };
  vm.runInNewContext(
    fs.readFileSync("docs/catalog.js", "utf8") + source,
    context,
  );
  assert.equal(vm.runInNewContext("enGuides.length", context), 24);
  assert.equal(
    vm.runInNewContext(
      "catalog.articles.every(([id,title,,body])=>guideText(id,title,body)[0]!==title)",
      context,
    ),
    true,
  );
  assert.equal(
    vm.runInNewContext('guideText("KB-001","Local","Original")[1]', context),
    "Original",
  );
});
test("SLA display rounds to minutes", () => {
  const remaining = require("./docs/desk.js");
  assert.equal(remaining(48 - 1 / 3600), "48 h jäljellä");
  assert.equal(remaining(10.5), "10 h 30 min jäljellä");
  assert.equal(remaining(0.5), "30 min jäljellä");
  assert.equal(remaining(-0.1), "Myöhässä");
});
test("browser ranks the symptom and named service first", () => {
  const vm = require("node:vm");
  const ctx = { URLSearchParams, location: { search: "" } };
  vm.runInNewContext(
    ["catalog", "language", "suggest"]
      .map((n) => fs.readFileSync("docs/" + n + ".js", "utf8"))
      .join("\n"),
    ctx,
  );
  for (const [q, k] of [
    ["Teamsissa kamera pimeni", "KB-007"],
    ["SharePointin kansioon ei pääse", "KB-024"],
    ["Teamsissa puheeni ei kuulu", "KB-003"],
    ["Kalasteluviesti Outlookissa", "KB-013"],
  ]) {
    assert.equal(ctx.bundledMatches(q)[0][0], k);
  }
});
