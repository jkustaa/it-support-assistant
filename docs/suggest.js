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
    b.textContent = tr(value);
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
  summary.textContent = tr("Häiriötiedotteen hallinta");
  editor.hidden = !staff;
  editor.append(summary);
  for (const [name, input, list] of [
    [tr("Palvelu"), service, catalog.services],
    [tr("Tilanne"), phase, catalog.phases],
    [tr("Kesto"), hours, [1, 4, 8]],
  ]) {
    const l = document.createElement("label");
    l.textContent = tr(name);
    for (const v of list)
      input.add(new Option(input === hours ? v + " h" : tr(v), v));
    l.append(input);
    editor.append(l);
  }
  save.textContent = tr("Julkaise tiedote");
  close.textContent = tr("Päätä häiriö");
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
    save.textContent = row ? tr("Päivitä tiedote") : tr("Julkaise tiedote");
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
        tr(name) +
        " · " +
        tr(state) +
        tr(" · Tiedote voimassa ") +
        when +
        tr(
          " asti. Jos ongelma koskee samaa palvelua, voit seurata tilannetta täällä.",
        );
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
      notices.textContent = tr("Häiriötietoja ei voitu päivittää.");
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
          ? tr("Päätetäänkö häiriö")
          : tr("Julkaistaanko tiedote kaikille käyttäjille")) +
          " · " +
          data.service +
          "?",
      )
    )
      return;
    busy = true;
    try {
      render(await api("/incident", data));
      info.textContent = ending
        ? tr("Tiedote poistettu.")
        : tr("Tiedote julkaistu.");
    } catch {
      info.textContent = tr(
        "Tallennus epäonnistui. Sulje hallinta ja tarkista tilanne.",
      );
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
      ([id]) =>
        !(
          id === "KB-019" &&
          ["mikrofoni", "kuulokkeet", "kamera"].some((w) => words.has(w))
        ) && !(id === "KB-014" && words.has("sharepoint")),
    )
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

  return hits.map(([id, title, keys, body]) => {
    const [label, solution] = guideText(id, title, body);
    return [id, label, keys, solution];
  });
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
  line.append(tr("Oliko ohje hyödyllinen? "));
  for (const [name, helpful] of [
    ["Kyllä", true],
    ["Ei", false],
  ]) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = tr(name);
    b.setAttribute("aria-label", key + " · " + tr(name));
    b.onclick = async () => {
      line.replaceChildren(tr("Lähetetään…"));
      try {
        await submit(helpful);
        line.textContent = tr("Kiitos palautteesta.");
      } catch {
        line.textContent = tr(
          "Palautetta ei voitu tallentaa. Voit silti jatkaa.",
        );
      }
    };
    line.append(b);
  }
  parent.append(line);
}

// Render only fixed event labels. No prompts, hidden reasoning or raw model output.
function showPath(parent, steps, outcome) {
  const labels = {
    privacy: tr("Tunnisteiden peittosäännöt suoritettu"),
    demo: tr("Selain tarkisti viestin tunnisteiden varalta"),
    search: tr("Ohjepankin sanahaku"),
    strands: tr("Strands käynnisti paikallisen työnkulun"),
    embed: tr("Merkityshaku · Qwen Embedding"),
    review: tr("Sopivuuden tarkistus · Qwen 2.5"),
    keyword: tr("Ohje löytyi sanahaulla"),
    semantic: tr("Malli hyväksyi valmiin ohjeen"),
    weak: tr("Osuma jäi epäselväksi"),
    rejected: tr("Malli ei vahvistanut osumaa"),
    miss: tr("Ohjetta ei löytynyt"),
    clarify: tr("Tarvitaan yksi tarkennus"),
    handoff: tr("Siirto tukipyyntöön"),
    error: tr("Mallihaku keskeytyi"),
    busy: tr("Mallihaku on varattu"),
  };
  const details = document.createElement("details");
  details.className = "lookupPath";
  const title = document.createElement("summary");
  title.textContent = tr("Näytä haun vaiheet");
  const list = document.createElement("ol");
  for (const step of [...steps, outcome]) {
    if (!Object.hasOwn(labels, step)) continue;
    const item = document.createElement("li");
    item.textContent = tr(labels[step]);
    list.append(item);
  }
  details.append(title, list);
  parent.append(details);
}

// Only reviewed public guide IDs can start a bounded diagnostic path.
function diagnostic(id, container, say, shortened, finish, solved) {
  const local = (fi, en) => (english ? en : fi);
  const paths = {
    "KB-003": [
      local(
        "Toimiiko mikrofoni muissa sovelluksissa?",
        "Does the microphone work in other apps?",
      ),
      local(
        "Valitse kokoussovelluksessa oikea mikrofoni. Kokeile testipuhelua.",
        "Select the microphone in the meeting app and make a test call.",
      ),
      local(
        "Tarkista mikrofonin mykistys ennen testipuhelua.",
        "Check the microphone mute switch before a test call.",
      ),
      local("Testipuhelu", "Test call"),
    ],
    "KB-007": [
      local(
        "Toimiiko kamera muissa sovelluksissa?",
        "Does the camera work in other apps?",
      ),
      local(
        "Tarkista kokoussovelluksen kameravalinta ja avaa esikatselu.",
        "Select the camera in the meeting app and open the preview.",
      ),
      local(
        "Tarkista suojaluukku ja sulje muut kameraa käyttävät sovellukset ennen esikatselua.",
        "Check the shutter and close other camera apps before previewing.",
      ),
      local("Kameran esikatselu", "Camera preview"),
    ],
    "KB-008": [
      local(
        "Kuuluuko ääni muissa sovelluksissa?",
        "Does audio work in other apps?",
      ),
      local(
        "Valitse kokoussovelluksen äänilaite. Kokeile testiääntä hiljaisella voimakkuudella.",
        "Select the output in the meeting app. Play a quiet test sound.",
      ),
      local(
        "Tarkista järjestelmän äänilaite ja mykistys. Kokeile testiääntä hiljaisella voimakkuudella.",
        "Check system output and mute settings. Play a quiet test sound.",
      ),
      local("Testiääni", "Test sound"),
    ],
    "KB-001": [
      local("Onko oikea tulostin valittuna?", "Is the right printer selected?"),
      local(
        "Tarkista tulostusjono ja kokeile testisivua.",
        "Check the print queue and try a test page.",
      ),
      local(
        "Valitse oikea tulostin ja kokeile testisivua.",
        "Select the right printer and try a test page.",
      ),
      local("Testisivu", "Test page"),
    ],
  };
  if (!Object.hasOwn(paths, id)) return;
  const [question, yes, no, test] = paths[id];
  const notes = [id];
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "diagnose";
  btn.textContent = local("Rajaa ongelmaa", "Troubleshoot");
  container.append(btn);
  function ask(value, options, respond) {
    const box = say(value, "clarify");
    choose(box, options, (choice) => {
      box.classList.remove("clarify");
      box.append(document.createTextNode(" " + choice));
      respond(options.indexOf(choice));
    });
    box.querySelector("button").focus();
  }
  function check(hint) {
    ask(
      hint + " " + local("Auttoiko testi?", "Did the test help?"),
      [
        local("Ongelma poistui", "Problem resolved"),
        local("Testi ei auttanut", "Test did not help"),
        local("En voi testata", "Unable to test"),
      ],
      (answer) => {
        if (!answer) return solved();
        notes.push(
          test +
            local(
              answer === 1 ? " ei auttanut." : " jäi tekemättä.",
              answer === 1 ? " did not help." : " was not performed.",
            ),
        );
        finish(notes.join(" · "));
      },
    );
  }
  btn.onclick = () => {
    btn.remove();
    if (shortened)
      return check(
        test +
          " · " +
          local("Kokeile ohjeen testiä.", "Try the test in the guide."),
      );
    ask(
      question,
      [local("Kyllä", "Yes"), local("Ei", "No"), local("En tiedä", "Not sure")],
      (answer) => {
        notes.push(
          question +
            " " +
            [
              local("Kyllä", "Yes"),
              local("Ei", "No"),
              local("En tiedä", "Not sure"),
            ][answer],
        );
        check(answer === 0 ? yes : no);
      },
    );
  };
}
