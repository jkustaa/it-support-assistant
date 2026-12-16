"use strict";
// Searches only bundled public articles. Drafts never leave the browser here.
const forms = (() => {
  const keys = new Set(catalog.articles.flatMap((row) => row[2].split(" ")));
  const roots = Object.fromEntries(
    [...keys].filter((k) => k.length >= 4).map((k) => [k, k]),
  );
  Object.assign(roots, catalog.roots);
  const out = new Map();
  for (const root of Object.keys(roots).sort())
    for (const suffix of ["", ...catalog.endings])
      if (!keys.has(root + suffix)) out.set(root + suffix, roots[root]);
  return out;
})();
function corrected(word) {
  if (word.length < 5 || word.length > 18) return;
  const candidates = catalog.typos.filter((t) => {
    if (t.length === word.length) {
      for (let i = 0; i < word.length - 1; i++)
        if (word.slice(0, i) + word[i + 1] + word[i] + word.slice(i + 2) === t)
          return true;
    }
    if (t.length === word.length + 1) {
      for (let i = 0; i < t.length; i++)
        if (t.slice(0, i) + t.slice(i + 1) === word) return true;
    }
    return false;
  });
  return candidates.length === 1 ? candidates[0] : undefined;
}
function choose(container, choices, submit) {
  const line = document.createElement("span");
  line.className = "rating";
  for (const value of choices) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = value;
    b.onclick = () => {
      line.remove();
      submit(value);
    };
    line.append(b);
  }
  container.append(line);
}
function servicePanel(root, api, staff) {
  const notices = document.createElement("div"),
    editor = document.createElement("details"),
    summary = document.createElement("summary");
  const service = document.createElement("select"),
    phase = document.createElement("select"),
    hours = document.createElement("select"),
    save = document.createElement("button"),
    close = document.createElement("button"),
    info = document.createElement("div");
  root.replaceChildren(notices, editor);
  summary.textContent = "Häiriötiedotteen hallinta";
  editor.hidden = !staff;
  editor.append(summary);
  for (const [name, input, list] of [
    ["Palvelu", service, catalog.services],
    ["Tilanne", phase, catalog.phases],
    ["Kesto", hours, [1, 4, 8]],
  ]) {
    const l = document.createElement("label");
    l.textContent = name;
    for (const v of list)
      input.add(new Option(input === hours ? v + " h" : v, v));
    l.append(input);
    editor.append(l);
  }
  save.textContent = "Julkaise tiedote";
  close.textContent = "Päätä häiriö";
  editor.append(save, close, info);
  let items = [],
    busy = false;
  function active() {
    return items.find((r) => r[0] === service.value);
  }
  function select() {
    const row = active();
    phase.value = row?.[1] || catalog.phases[0];
    close.hidden = !row;
    save.textContent = row ? "Päivitä tiedote" : "Julkaise tiedote";
  }
  service.onchange = select;
  function render(data) {
    items = data.items;
    notices.replaceChildren();
    for (const [name, state, end] of items) {
      const line = document.createElement("div");
      line.className = "outage";
      const when = new Date(end.replace(" ", "T") + "Z").toLocaleString(
        "fi-FI",
        { dateStyle: "short", timeStyle: "short" },
      );
      line.textContent =
        name +
        " · " +
        state +
        " · Tiedote voimassa " +
        when +
        " asti. Jos ongelma koskee samaa palvelua, voit seurata tilannetta täällä.";
      notices.append(line);
    }
    select();
  }
  async function refresh() {
    if (busy || editor.open) return;
    busy = true;
    try {
      render(await api("/incidents", {}));
    } catch {
      notices.textContent = "Häiriötietoja ei voitu päivittää.";
    } finally {
      busy = false;
    }
  }
  async function change(ending) {
    if (busy) return;
    const data = {
      confirmed: true,
      service: service.value,
      phase: ending ? "" : phase.value,
      hours: Number(hours.value),
      revision: active()?.[3] || 0,
    };
    if (
      !confirm(
        (ending
          ? "Päätetäänkö häiriö"
          : "Julkaistaanko tiedote kaikille käyttäjille") +
          " · " +
          data.service +
          "?",
      )
    )
      return;
    busy = true;
    try {
      render(await api("/incident", data));
      info.textContent = ending ? "Tiedote poistettu." : "Tiedote julkaistu.";
    } catch {
      info.textContent =
        "Tallennus epäonnistui. Sulje hallinta ja tarkista tilanne.";
    } finally {
      busy = false;
    }
  }
  save.onclick = () => change(false);
  close.onclick = () => change(true);
  editor.ontoggle = () => {
    if (!editor.open) {
      info.textContent = "";
      refresh();
    }
  };
  refresh();
  return {
    refresh,
    mode(isStaff) {
      editor.open = false;
      editor.hidden = !isStaff;
      refresh();
    },
  };
}

function bundledMatches(raw) {
  const q = raw
    .toLowerCase()
    .trim()
    .replace(/\s+/g, " ")
    .replace(/[.!?]+$/, "");
  const words = new Set(q.match(/[\p{L}\d]+/gu) || []);
  const direct = new Set(words);
  for (const word of [...words]) {
    const product = forms.get(word) || corrected(word);
    if (product) direct.add(product);
    const term = Object.hasOwn(catalog.aliases, word)
      ? catalog.aliases[word]
      : product;
    if (term) words.add(term);
  }
  if (q.includes("windows") && q.includes("päivit")) words.add("windowsupdate");
  for (const [phrase, term] of Object.entries(catalog.phrases))
    if (q.includes(phrase)) words.add(term);
  const hits = catalog.articles
    .filter(
      ([, title, keys]) =>
        title.toLowerCase() === q || keys.split(" ").some((k) => words.has(k)),
    )
    .sort(
      (a, b) =>
        Number(b[2].split(" ").some((k) => direct.has(k))) -
        Number(a[2].split(" ").some((k) => direct.has(k))),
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

// A rating is independent of closing the chat or filing a ticket.
function rateArticle(parent, key, submit) {
  const line = document.createElement("span");
  line.className = "rating";
  line.setAttribute("role", "status");
  line.append("Oliko ohje hyödyllinen? ");
  for (const [name, helpful] of [
    ["Kyllä", true],
    ["Ei", false],
  ]) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = name;
    b.setAttribute("aria-label", key + " · " + name);
    b.onclick = async () => {
      line.replaceChildren("Lähetetään…");
      try {
        await submit(helpful);
        line.textContent = "Kiitos palautteesta.";
      } catch {
        line.textContent = "Palautetta ei voitu tallentaa. Voit silti jatkaa.";
      }
    };
    line.append(b);
  }
  parent.append(line);
}

// Render only fixed event labels. No prompts, hidden reasoning or raw model output.
function showPath(parent, steps, outcome) {
  const labels = {
    privacy: "Tunnisteiden peittosäännöt suoritettu",
    demo: "Selain tarkisti viestin tunnisteiden varalta",
    search: "Ohjepankin sanahaku",
    strands: "Strands käynnisti paikallisen työnkulun",
    embed: "Merkityshaku · Qwen Embedding",
    review: "Sopivuuden tarkistus · Qwen 2.5",
    keyword: "Ohje löytyi sanahaulla",
    semantic: "Malli hyväksyi valmiin ohjeen",
    weak: "Osuma jäi epäselväksi",
    rejected: "Malli ei vahvistanut osumaa",
    miss: "Ohjetta ei löytynyt",
    clarify: "Tarvitaan yksi tarkennus",
    handoff: "Siirto tukipyyntöön",
    error: "Mallihaku keskeytyi",
    busy: "Mallihaku on varattu",
  };
  const details = document.createElement("details");
  details.className = "lookupPath";
  const title = document.createElement("summary");
  title.textContent = "Näytä haun vaiheet";
  const list = document.createElement("ol");
  for (const step of [...steps, outcome]) {
    if (!Object.hasOwn(labels, step)) continue;
    const item = document.createElement("li");
    item.textContent = labels[step];
    list.append(item);
  }
  details.append(title, list);
  parent.append(details);
}
