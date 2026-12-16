const byId = (id) => document.getElementById(id);
const [
  gate,
  login,
  secret,
  notice,
  home,
  browse,
  lock,
  archive,
  refresh,
  items,
  more,
  conversation,
  resetChat,
  log,
  examples,
  busy,
  chatForm,
  msg,
  send,
  heading,
  hint,
  ticket,
  issue,
  impact,
  attempted,
  save,
  result,
] = [
  "gate",
  "login",
  "secret",
  "notice",
  "home",
  "browse",
  "lock",
  "archive",
  "refresh",
  "items",
  "more",
  "conversation",
  "resetChat",
  "log",
  "examples",
  "busy",
  "chatForm",
  "msg",
  "send",
  "heading",
  "hint",
  "ticket",
  "issue",
  "impact",
  "attempted",
  "save",
  "result",
].map(byId);
const logBox = byId("log"),
  messages = [],
  fields = [
    "issue",
    "impact",
    "attempted",
    "priority",
    "state",
    "resolution",
  ].map(byId);
const empty = ["", "", "", "P3", "Uusi", ""];
const state = byId("state"),
  resolution = byId("resolution"),
  filters = byId("filters"),
  sf = byId("stateFilter"),
  pf = byId("priorityFilter");
for (const option of state.options) sf.add(option.cloneNode(true));
for (const option of byId("priority").options)
  pf.add(new Option(option.value, option.value));
function syncSolution() {
  const resolved = state.value === "Ratkaistu";
  byId("solutionBox").hidden = !resolved;
  resolution.required = resolved;
  byId("reuse").hidden =
    role !== "admin" ||
    !editing ||
    editing.fields[4] !== "Ratkaistu" ||
    !resolved;
}
state.onchange = syncSolution;
byId("direct").onclick = () => {
  if (saved) resetChat.click();
  if (!saved) issue.focus();
};
let applied = {},
  seen = new Set(),
  misses = 0;

const main = document.querySelector("main"),
  nav = document.querySelector("nav");
let role = "",
  key = "",
  editing = null,
  draft = empty,
  saved = false,
  browsing = false,
  cursor;
let pending = false,
  idle;
function touch() {
  clearTimeout(idle);
  if (key) idle = setTimeout(logout, 15 * 60 * 1000);
}
document.addEventListener("keydown", touch);
document.addEventListener("pointerdown", touch);
function passwordScreen() {
  nav.hidden = main.hidden = login.hidden = true;
  gate.hidden = byId("change").hidden = false;
  notice.textContent = "Aseta uusi salasana ja kirjaudu uudelleen.";
  byId("newPassword").focus();
}
byId("passwordButton").onclick = () => {
  if (
    confirm(
      "Salasanan vaihto sulkee työtilan ja hävittää luonnokset. Jatketaanko?",
    )
  )
    passwordScreen();
};
byId("change").onsubmit = async (e) => {
  e.preventDefault();
  const password = byId("newPassword").value;
  if (password !== byId("repeat").value) {
    notice.textContent = "Salasanat eivät täsmää.";
    return;
  }
  try {
    await post("/password", { password });
    location.reload();
  } catch {
    notice.textContent = "Vaihto epäonnistui. Valitse uusi salasana.";
  }
};
login.onsubmit = async (e) => {
  e.preventDefault();
  const password = secret.value;
  secret.value = "";
  const button = login.querySelector("button");
  const otp = byId("otp").value.trim();
  byId("otp").value = "";
  button.disabled = true;
  try {
    const data = await post("/login", {
      username: byId("username").value.trim(),
      otp,
      password,
    });
    signedIn(data);
  } catch (err) {
    key = "";
    notice.textContent =
      err.message === "429"
        ? "Liian monta yritystä. Odota minuutti."
        : "Kirjautuminen epäonnistui.";
  } finally {
    button.disabled = false;
  }
};
async function logout() {
  document.body.hidden = true;
  try {
    await post("/logout", {});
  } finally {
    location.reload();
  }
}
lock.onclick = logout;
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
async function post(path, data) {
  const response = await fetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF": key,
    },
    body: JSON.stringify(data),
  });
  if ((response.status === 401 || response.status === 403) && key)
    location.reload();
  if (!response.ok) throw Error(String(response.status));
  return response.json();
}
function bubble(text, style = "") {
  const p = document.createElement("p");
  p.textContent = text;
  p.className = style;
  logBox.append(p);
  logBox.scrollTop = logBox.scrollHeight;
  return p;
}
examples.onclick = (e) => {
  if (e.target.tagName === "BUTTON") {
    msg.value = e.target.textContent;
    chatForm.requestSubmit();
  }
};
msg.onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    chatForm.requestSubmit();
  }
};
chatForm.onsubmit = async (e) => {
  e.preventDefault();
  let text = msg.value.trim();
  if (!text || send.disabled) return;
  send.disabled = true;
  try {
    const safe = await post("/mask", { text });
    if (safe.text !== text) {
      msg.value = safe.text;
      busy.textContent =
        "Tunnistetietoja peitettiin. Tarkista viesti ja lähetä uudelleen.";
      send.disabled = false;
      return;
    }
  } catch {
    send.disabled = false;
    busy.textContent = "Tarkistus epäonnistui.";
    return;
  }
  logBox.querySelector(".clarify")?.remove();
  examples.remove();
  if (!messages.length && !saved) {
    if (browsing) {
      if (!draft[0]) draft = [text, ...draft.slice(1)];
    } else if (!issue.value) issue.value = text;
  }
  messages.push(text);
  if (messages.length > 8) messages.shift();
  byId("feedback").hidden = true;
  msg.value = "";
  bubble(text, "me");
  send.disabled = true;
  busy.textContent = "Haen sopivaa ohjetta…";
  try {
    const data = await post("/chat", { history: messages.slice(-8) });
    showPath(
      logBox,
      data.steps,
      data.choices ? "clarify" : data.handoff ? "handoff" : data.method,
    );
    if (data.choices) {
      misses = 1;
      const box = bubble(data.answer, "clarify");
      choose(box, data.choices, (v) => {
        msg.value = v;
        chatForm.requestSubmit();
      });
      logBox.scrollTop = logBox.scrollHeight;
      return;
    }
    if (
      misses === 1 &&
      messages.length === 2 &&
      !browsing &&
      !saved &&
      issue.value === messages[0] &&
      data.sources.length
    )
      issue.value += " · " + text;
    const fresh = data.sources.filter(([id]) => !seen.has(id));
    misses = data.sources.length ? 0 : misses + 1;
    if (data.handoff || (data.sources.length && !fresh.length) || misses >= 2) {
      bubble(
        saved
          ? "Tukipyyntö on jo tallennettu. Voit muokata sitä Tukipyynnöt-näkymässä."
          : "Siirry tukipyyntöön ja kirjaa, mitä olet jo kokeillut.",
      );
      chatForm.hidden = true;
      if (!browsing && !saved) impact.focus();
      return;
    }
    clearHint();
    fresh.forEach(([id]) => seen.add(id));
    const reply = bubble(data.answer);
    if (fresh.length)
      add(
        "small",
        data.method === "semantic"
          ? " Paikallinen Qwen arvioi valmiin ohjeen sopivaksi."
          : " Osuma löytyi hakusanoilla ilman kielimallia.",
        reply,
      );
    byId("feedback").hidden = !fresh.length || Boolean(saved);
    for (const [key, title, solution] of fresh) {
      const box = bubble(key + " · " + title + "\n" + solution, "source");
      const receipt = data.receipts?.[key];
      if (receipt)
        rateArticle(box, key, (helpful) =>
          post("/feedback", { receipt, helpful }),
        );
    }
    logBox.scrollTop = logBox.scrollHeight;
  } catch {
    bubble("Yhteys paikalliseen palvelimeen epäonnistui.");
  } finally {
    busy.textContent = "";
    send.disabled = false;
  }
};
const values = () => fields.map((f) => f.value);
const clearHint = watchDraft(issue, seen, () => !browsing && !saved);
function fill(data, readonly = false) {
  clearHint();
  if (role === "requester" && editing) readonly = true;
  fields.forEach((f, i) => {
    f.value = data[i];
    f.disabled = readonly || (role === "requester" && i >= 3);
  });
  syncSolution();
  save.hidden = byId("assist").hidden =
    role === "requester" && Boolean(editing);
  save.disabled = readonly;
  byId("assist").disabled = readonly;
}
function discard() {
  return (
    !pending &&
    (!editing ||
      values().every((v, i) => v === editing.fields[i]) ||
      confirm("Hylätäänkö tallentamattomat muutokset?"))
  );
}
const draftHint = hint.textContent;
function show(list) {
  browsing = list;
  archive.hidden = !list;
  conversation.hidden = list;
  home.classList.toggle("active", !list);
  browse.classList.toggle("active", list);
  ticket.hidden = list;
  editing = null;
  result.textContent = list ? "" : saved || "";
  heading.textContent = list ? "Valitse tukipyyntö" : "Tukipyyntöluonnos";
  hint.textContent = list
    ? role === "requester"
      ? "Näet vain omat pyyntösi."
      : "Avaa pyyntö luettelosta tarkastelua ja muokkaamista varten."
    : draftHint;
  save.textContent = list ? "Tallenna muutokset" : "Tallenna tukipyyntö";
  fill(list ? empty : draft, Boolean(!list && saved));
}
home.onclick = () => {
  if (browsing && discard()) show(false);
};
browse.onclick = () => {
  if (browsing || pending) return;
  draft = values();
  show(true);
  loadList();
};
async function loadList(append = false) {
  if (pending) return;
  pending = true;
  more.hidden = true;
  if (!append) items.replaceChildren();
  try {
    const data = await post("/tickets", {
      ...applied,
      ...(append ? { before: cursor } : {}),
    });
    const t = data.totals;
    byId("totals").textContent =
      "Kaikki pyynnöt · Avoinna " +
      t.active +
      " · Myöhässä " +
      t.overdue +
      " · Ajallaan ratkaistu " +
      t.ontime +
      "/" +
      t.resolved;
    byId("snapshot").textContent =
      "Ratkaisuaika · tarkistettu " +
      new Date().toLocaleTimeString("fi-FI") +
      " · Päivitä saadaksesi uusimman tilanteen";
    if (!data.items.length && !append)
      items.textContent = "Ei tallennettuja tukipyyntöjä.";
    for (const [
      id,
      date,
      title,
      priority,
      phase,
      closed,
      solution,
      sla,
    ] of data.items) {
      const b = document.createElement("button"),
        meta = document.createElement("small");
      meta.textContent =
        "#" + id + " · " + priority + " · " + phase + " · " + sla;
      if (/^(Ylittynyt|Myöhässä)/.test(sla)) meta.className = "late";
      b.append(meta, title);
      if (solution) {
        const preview = document.createElement("small");
        preview.textContent = solution;
        b.append(preview);
      }
      b.onclick = async () => {
        if (!discard()) return;
        pending = true;
        try {
          editing = { ...(await post("/ticket", { id })), id };
          for (const row of items.children)
            row.classList.toggle("active", row === b);
          heading.textContent = "Tukipyyntö #" + id;
          hint.textContent =
            "Luotu " +
            date +
            " UTC · Versio " +
            editing.revision +
            (closed ? " · Ratkaistu " + closed + " UTC" : "");
          ticket.hidden = false;
          fill(editing.fields);
          result.textContent = "";
          issue.focus();
        } catch {
          result.textContent = "Pyyntöä ei voitu avata.";
        } finally {
          pending = false;
        }
      };
      items.append(b);
      cursor = id;
    }
    more.hidden = !data.more;
  } catch {
    result.textContent = "Haku epäonnistui. Tarkista palvelin ja käyttöavain.";
  } finally {
    pending = false;
  }
}
filters.onsubmit = (e) => {
  e.preventDefault();
  refresh.click();
};
byId("solutions").onclick = () => {
  if (!pending) {
    filters.reset();
    sf.value = "Ratkaistu";
    refresh.click();
  }
};
byId("allTickets").onclick = () => {
  if (!pending) {
    filters.reset();
    refresh.click();
  }
};
refresh.onclick = () => {
  if (discard()) {
    applied = {
      state: sf.value,
      priority: pf.value,
      query: byId("query").value.trim(),
    };
    show(true);
    loadList();
  }
};
more.onclick = () => loadList(true);
ticket.onsubmit = async (e) => {
  e.preventDefault();
  if (save.disabled || pending || (browsing && !editing)) return;
  if (
    values()
      .slice(0, 3)
      .some((v) => !v.trim()) ||
    (resolution.required && !resolution.value.trim())
  ) {
    result.textContent = "Täytä kaikki näkyvät kentät.";
    return;
  }
  pending = true;
  const before = values();
  try {
    const check = await post("/assist", ticketData());
    if (!unchanged(before)) return;
    if (applyMasks(check)) {
      result.textContent =
        "Tietoja peitettiin. Tarkista kentät ja vahvista uudelleen.";
      return;
    }
  } catch {
    result.textContent = "Tarkistus epäonnistui.";
    return;
  } finally {
    pending = false;
  }
  if (
    !confirm(
      editing
        ? (editing.fields[4] === "Ratkaistu" && !resolution.required
            ? "Avaaminen poistaa aiemman ratkaisun ja ratkaisuajan. "
            : "") +
            "Tallennetaanko muutokset pyyntöön #" +
            editing.id +
            "?"
        : "Tallennetaanko tiedot tukirekisteriin?",
    )
  )
    return;
  pending = true;
  fill(values(), true);
  try {
    const data = await post(editing ? "/update" : "/save", {
      confirmed: true,
      id: editing?.id,
      revision: editing?.revision,
      ...Object.fromEntries(fields.map((f) => [f.id, f.value])),
      resolution: resolution.required ? resolution.value : "",
    });
    if (editing) {
      editing = null;
      ticket.hidden = true;
      heading.textContent = "Muutokset tallennettu";
      hint.textContent = "Tukipyyntö #" + data.id;
      result.textContent = "";
      pending = false;
      await loadList();
    } else {
      saved =
        "Tallennettu numerolla #" +
        data.id +
        ". Tuki näkee pyynnön rekisterissä.";
      result.textContent = saved;
      byId("feedback").hidden = true;
    }
  } catch (err) {
    result.textContent =
      err.message === "409"
        ? "Pyyntö on muuttunut. Kopioi muutoksesi talteen ja päivitä luettelo."
        : "Tallennusta ei voitu vahvistaa. Tarkista luettelo.";
    fill(values());
  } finally {
    pending = false;
  }
};
byId("handoffChat").onclick = () => {
  byId("feedback").hidden = chatForm.hidden = true;
  bubble(
    "Täydennä vaikutus ja kokeillut vaiheet. Tallenna vasta tarkistettuasi tiedot.",
  );
  impact.focus();
};
byId("solvedChat").onclick = () => {
  if (
    !pending &&
    !send.disabled &&
    !saved &&
    confirm("Tyhjennetäänkö keskustelu ja luonnos ilman tallennusta?")
  ) {
    clearChat();
    busy.textContent = "Ongelma ratkaistu. Tukipyyntöä ei luotu.";
  }
};
resetChat.onclick = () => {
  if (pending || send.disabled) return;
  if (
    !saved &&
    (messages.length || values().some((v, i) => v !== empty[i])) &&
    !confirm("Hylätäänkö keskustelu ja luonnos?")
  )
    return;
  clearChat();
};
function clearChat() {
  busy.textContent = "";
  byId("feedback").hidden = true;
  saved = false;
  chatForm.hidden = false;
  messages.length = 0;
  seen.clear();
  misses = 0;
  draft = empty;
  logBox.querySelectorAll("p:not(:first-of-type)").forEach((p) => p.remove());
  logBox.append(examples);
  msg.value = "";
  show(false);
}

// Panels share the authenticated client. Never render imported markup.
const panel = byId("panel"),
  content = byId("content"),
  statusLine = byId("panelStatus");
const ticketData = () => Object.fromEntries(fields.map((f) => [f.id, f.value]));
const unchanged = (before) => values().every((value, i) => value === before[i]);
const privateFields = [issue, impact, attempted, resolution];
function applyMasks(data) {
  let changes = false;
  privateFields.forEach((f, i) => {
    if (f.value.trim() !== data.fields[i]) {
      f.value = data.fields[i];
      changes = true;
    }
  });
  return changes;
}
function add(tag, text, parent = content) {
  const element = document.createElement(tag);
  element.textContent = text;
  parent.append(element);
  return element;
}
function action(label, fn) {
  const b = add("button", label);
  b.onclick = async () => {
    b.disabled = true;
    statusLine.textContent = "";
    try {
      await fn();
    } catch (err) {
      statusLine.textContent =
        err.message === "409"
          ? "Tiedot ovat muuttuneet. Avaa näkymä uudelleen."
          : "Toiminto epäonnistui. Tarkista tiedot, lähde ja yhteys.";
    } finally {
      b.disabled = false;
    }
  };
  return b;
}
let generation = 0;
function openPanel(title) {
  generation++;
  byId("panelTitle").textContent = title;
  content.replaceChildren();
  statusLine.textContent = "";
  if (!panel.open) panel.showModal();
  return generation;
}
byId("closePanel").onclick = () => panel.close();
panel.onclose = () => {
  generation++;
  content.replaceChildren();
};
async function view(title, path, payload, render) {
  const request = openPanel(title);
  statusLine.textContent = "Ladataan…";
  try {
    const data = await post(path, payload);
    if (generation !== request || !panel.open) return;
    statusLine.textContent = "";
    render(data);
  } catch {
    if (generation === request)
      statusLine.textContent =
        "Tietoja ei voitu hakea. Tarkista syöte ja yhteys.";
  }
}
byId("openStats").onclick = () =>
  view("Palvelutasot", "/stats", {}, (data) => {
    add("h3", "Mahdolliset häiriöt · 30 min");
    add(
      "small",
      "Enintään 500 uusinta pyyntöä. Vähintään kolme eri tunnusta ja sama palvelu avoimissa pyynnöissä.",
    );
    if (!data.clusters.length) add("p", "Ei havaittuja ryhmiä.");
    for (const group of data.clusters) {
      add(
        "h4",
        group.service +
          " · " +
          group.count +
          " pyyntöä · " +
          group.users +
          " tunnusta",
      );
      add(
        "p",
        "Tarkista uusimmat pyynnöt " +
          group.ids.map((id) => "#" + id).join(", ") +
          ". Julkaise häiriötiedote vasta, kun olet varmistanut yhteisen syyn.",
      );
    }
    add("h3", "Chatin vastaukset · 90 päivää");
    const [hit, miss, handoff] = data.usage;
    add(
      "p",
      "Ohje löytyi " +
        hit +
        " · Ilman ohjetta " +
        miss +
        " · Ohjaus lomakkeelle " +
        handoff,
    );
    add(
      "small",
      "Laskenta koskee palvelimen vastauksia. Ilman ohjetta jäävät myös mallipalvelun virheet.",
    );
    add("h3", "Ohjepalaute · 90 päivää");
    add(
      "small",
      "Vapaaehtoiset arviot. Luvut kertovat arvioista, eivät käyttäjien tai ratkaistujen pyyntöjen määrästä.",
    );
    const votes = data.ratings.reduce((n, [, yes, no]) => n + yes + no, 0);
    const yes = data.ratings.reduce((n, [, count]) => n + count, 0);
    add(
      "p",
      votes
        ? yes +
            " / " +
            votes +
            " arviota myönteisiä (" +
            Math.round((100 * yes) / votes) +
            " %)"
        : "Ei palautetta tällä jaksolla.",
    );
    if (data.review.length) {
      add("h4", "Tarkista ohjeet · " + data.review.join(", "));
      add(
        "small",
        "Vähintään kolme kielteistä arviota ja enemmän kielteisiä kuin myönteisiä. Tarkista sisältö ja hakusanat ennen muutoksia.",
      );
    }
    for (const [key, positive, negative] of data.ratings)
      add(
        "div",
        key + " · Hyödyllinen " + positive + " · Ei auttanut " + negative,
      );
    add("h3", "Tukipyynnöt");
    const total = Object.values(data.states).reduce((a, b) => a + b, 0);
    add("strong", total === 1 ? "1 tukipyyntö" : total + " tukipyyntöä");
    add(
      "p",
      "Avoimia myöhässä " +
        data.late +
        "\nAjallaan ratkaistu " +
        (data.percent === null
          ? "–"
          : data.percent.toLocaleString("fi-FI") + " %") +
        "\nKeskimääräinen ratkaisuaika " +
        (data.hours === null ? "–" : data.hours.toLocaleString("fi-FI") + " h"),
    );
    for (const [name, counts] of [
      ["Käsittelytilat", data.states],
      ["Prioriteetit", data.levels],
    ]) {
      add("h3", name);
      for (const [label, n] of Object.entries(counts)) {
        const row = add("div", "");
        row.className = "metric";
        add("span", label, row);
        const bar = add("progress", "", row);
        bar.max = total || 1;
        bar.value = n;
        add("b", n, row);
      }
    }
    add(
      "small",
      "Koko rekisteri. Aika ja prosentti lasketaan vain ratkaistuista pyynnöistä.",
    );
  });
byId("assist").onclick = () => {
  if (!issue.value.trim()) {
    issue.focus();
    return;
  }
  if (pending || save.disabled) return;
  const before = values();
  view(
    "Tukipyynnön tarkistus",
    "/assist",
    { ...ticketData(), history: editing ? [] : messages.slice(-8) },
    (data) => {
      add("strong", data.category + " · " + data.priority);
      add("small", data.reason + ". Tarkista ehdotus ennen käyttöä.");
      add("p", data.summary);
      if (!unchanged(before) || save.disabled) return;
      action("Käytä ehdotusta", () => {
        applyMasks(data);
        if (role !== "requester") byId("priority").value = data.priority;
        panel.close();
      });
    },
  );
};
function cardEditor(origin, initial = {}) {
  add(
    "p",
    "Kirjoita yleinen ohje omin sanoin. Poista nimet, tunnisteet ja organisaation tiedot. Hyväksytty ohje tulee myös paikallisen mallin hakuun.",
  );
  const inputs = {};
  for (const [key, label, max] of [
    ["title", "Otsikko", 100],
    ["keywords", "Hakusanat välilyönnein", 120],
    ["solution", "Ratkaisu", 600],
  ]) {
    const field = add(
      key === "solution" ? "textarea" : "input",
      "",
      add("label", label),
    );
    field.maxLength = max;
    field.value = initial[key] || "";
    inputs[key] = field;
  }
  action("Hyväksy paikalliseen hakuun", async () => {
    const data = Object.fromEntries(
      Object.entries(inputs).map(([k, f]) => [k, f.value.trim()]),
    );
    if (Object.values(data).some((v) => !v || v.includes("[peitetty]"))) {
      statusLine.textContent = "Täytä kentät ja poista peitetyt kohdat.";
      return;
    }
    if (
      !confirm("Oletko tarkistanut ohjeen ja poistanut kaikki tunnistetiedot?")
    )
      return;
    const request = generation;
    const result = await post("/approve", {
      ...origin,
      ...data,
      confirmed: true,
    });
    if (request === generation) {
      openPanel("Ohje tallennettu");
      add("p", result.id + " · " + data.title);
    }
  }).className = "primary";
}
byId("reuse").onclick = () => {
  if (!editing || pending) return;
  if (!unchanged(editing.fields)) {
    result.textContent = "Tallenna muutokset ja avaa pyyntö uudelleen.";
    return;
  }
  const id = editing.id;
  view("Tarkista ratkaisu", "/candidate", { id }, (data) =>
    cardEditor({ id, revision: data.revision }, data),
  );
};
byId("report").onclick = () =>
  view("Tukipyyntöraportti", "/report", applied, renderReport);
byId("openLibrary").onclick = () =>
  view("Ohjepankki", "/library", {}, (data) => {
    transferPanel(data);
    const configure = async (payload, question) => {
      if (!confirm(question)) return;
      const request = generation;
      await post("/configure", { ...payload, confirmed: true });
      if (request === generation) byId("openLibrary").click();
    };
    add("h3", "Paikallinen sanasto");
    add(
      "small",
      "Lisää tarkistettu yleinen sanamuoto tai kirjoitusvirhe paikalliseen chatiin. Käytä 4–32 kirjainta ilman nimiä tai tunnisteita.",
    );
    const term = add("input", "");
    term.placeholder = "Esim. printterii";
    term.maxLength = 32;
    term.setAttribute("aria-label", "Uusi hakusana");
    const target = add("select", "");
    target.setAttribute("aria-label", "Hakusanan ohje");
    for (const [id, title] of data.articles)
      target.add(new Option(id + " · " + title, id));
    action("Hyväksy hakusana", () => {
      const word = term.value.trim().toLowerCase();
      if (!/^[a-zåäö]{4,32}$/.test(word)) {
        statusLine.textContent = "Kirjoita yksi sana, 4–32 kirjainta.";
        return;
      }
      return configure(
        { article: target.value, word },
        "Liitetäänkö sana " +
          word +
          " ohjeeseen " +
          target.value +
          " kaikille käyttäjille?",
      );
    });
    for (const [word, article] of data.vocabulary)
      action("Poista " + word + " · " + article, () =>
        configure({ article, word, remove: true }, "Poistetaanko hakusana?"),
      );
    add("h3", "Valmistajan ohjeet");
    if (!Object.keys(data.catalog).length)
      add(
        "p",
        "Verkkohaku on pois käytöstä. Palvelimen käynnistysasetus on SUPPORT_WEB=1.",
      );
    else
      add(
        "small",
        "Valinta hakee yhden sivun osoitteesta support.apple.com. Apple näkee yhteyden IP-osoitteen. Tukipyynnön tietoja ei lähetetä.",
      );
    for (const [code, label] of Object.entries(data.catalog)) {
      action("Hae · " + label, () =>
        view("Lähteen esikatselu", "/preview", { code }, (source) => {
          add("small", source.url);
          add("small", "Tarkista lähde. Esikatselu on voimassa 10 minuuttia.");
          const preview = add("p", source.text);
          preview.className = "preview";
          cardEditor({ code, digest: source.digest });
        }),
      );
    }
    add("h3", "Hyväksytyt lisäohjeet");
    if (!data.cards.length)
      add("small", "Voit tehdä ohjeen myös avaamalla ratkaistun tukipyynnön.");
    for (const [
      card,
      title,
      source,
      date,
      solution,
      expires,
      expired,
    ] of data.cards) {
      add("h4", title);
      add("small", card + " · " + source + " · " + date + " UTC");
      add("p", solution);
      add(
        "strong",
        (expired ? "Pois hausta · " : "Haussa · ") +
          "Vanhenee " +
          expires +
          " UTC",
      );
      const duration = add("select", "");
      duration.setAttribute("aria-label", "Voimassaolo " + card);
      for (const days of [180, 30, 90, 365, 0])
        duration.add(
          new Option(days ? days + " päivää" : "Pois hausta heti", days),
        );
      action("Päivitä voimassaolo", () =>
        configure(
          { article: card, days: Number(duration.value) },
          Number(duration.value)
            ? "Vahvistatko tarkistaneesi ohjeen ja sen lähteen?"
            : "Poistetaanko ohje hausta?",
        ),
      );
      action("Poista ohje", async () => {
        if (
          !confirm(
            "Poistetaanko ohje " + card + " pysyvästi paikallisesta hausta?",
          )
        )
          return;
        const request = generation;
        await post("/withdraw", { card, confirmed: true });
        if (request === generation) byId("openLibrary").click();
      });
    }
  });

byId("openDesk").onclick = () => {
  if (pending || (browsing && !discard())) return;
  nav.hidden = main.hidden = true;
  byId("deskPanel").hidden = false;
  const leave = mountDesk(byId("workspace"), post);
  byId("closeDesk").onclick = () => {
    if (!leave()) return;
    byId("deskPanel").hidden = true;
    byId("workspace").shadowRoot.replaceChildren();
    nav.hidden = main.hidden = false;
    if (browsing) {
      show(true);
      loadList();
    }
  };
};
function signedIn(data) {
  byId("openDesk").hidden = data.role === "requester";
  byId("sso").hidden = true;
  byId("diagnostics").hidden = data.role !== "admin";
  byId("audit").hidden = data.role !== "admin";
  byId("passwordButton").hidden = Boolean(data.external);
  byId("mfa").hidden = Boolean(data.external || data.mfa);
  key = data.csrf;
  role = data.role;
  touch();
  if (data.reset) {
    passwordScreen();
    return;
  }
  const roles = {
    requester: "Käyttäjä",
    support: "IT-tuki",
    admin: "Ylläpitäjä",
  };
  byId("account").textContent = data.username + " · " + roles[role];
  byId("openLibrary").hidden = role !== "admin";
  byId("openStats").hidden = role === "requester";
  if (role === "requester") {
    browse.textContent = "Omat pyynnöt";
    byId("assist").textContent = "Tarkista luonnos";
  }
  gate.hidden = true;
  const services = servicePanel(byId("services"), post, role !== "requester");
  setInterval(() => {
    if (!document.hidden && !document.body.hidden) services.refresh();
  }, 60000);
  main.hidden = nav.hidden = false;
  document.querySelector(".skip").hidden = false;
  show(false);
}
async function initSignIn() {
  const hash = location.hash;
  if (hash === "#mfa-enabled") {
    notice.textContent =
      "Kaksivaiheinen kirjautuminen on käytössä. Odota seuraavaa koodia ja kirjaudu uudelleen.";
  }
  if (hash.startsWith("#sso") || hash === "#mfa-enabled")
    history.replaceState(null, "", "/");
  try {
    const features = await (await fetch("/features")).json();
    if (features.brand) {
      byId("brand").textContent = features.brand;
      document.title = features.brand + " · Tukityöpöytä";
    }
    if (["teal", "plum"].includes(features.theme))
      document.body.dataset.theme = features.theme;
    if (hash === "#sso") {
      signedIn(await post("/sso/resume", {}));
      return;
    }
    if (hash === "#sso-failed")
      notice.textContent =
        "Microsoft-kirjautuminen epäonnistui. Tarkista käyttöoikeus.";

    byId("sso").hidden = !features.entra || Boolean(key);
  } catch {
    notice.textContent = "Kirjautumispalveluun ei saatu yhteyttä.";
  }
}
byId("sso").onclick = async () => {
  try {
    location.assign((await post("/sso/start", {})).url);
  } catch {
    notice.textContent = "Microsoft-kirjautuminen ei ole käytettävissä.";
  }
};
byId("audit").onclick = () =>
  view("Viimeiset tapahtumat", "/audit", {}, (data) => {
    add("small", "100 uusinta tapahtumaa · UTC");
    const terms = {
      login: "Kirjautuminen",
      "login entra": "Microsoft-kirjautuminen",
      request: "Pyyntö",
      completed: "Valmis",
      "backup verified": "Varmuuskopio tarkistettu",
      "backup failed": "Varmuuskopio epäonnistui",
      manage: "Hallinta",
      Denied: "Estetty",
      Unauthorized: "Tunnistautuminen epäonnistui",
      Limited: "Yritysraja täynnä",
      Conflict: "Ristiriita",
      "/mfa/start": "Tunnistussovelluksen käyttöönotto",
      "/mfa/confirm": "Tunnistussovellus vahvistettu",
    };
    for (const [stamp, actor, event] of data.events) {
      const [first, ...rest] = event.split(" ");
      add(
        "p",
        stamp +
          " · " +
          actor +
          " · " +
          (terms[event] || [terms[first] || first, ...rest].join(" ")),
      );
    }
  });
byId("mfa").onclick = () => {
  openPanel("Kaksivaiheinen kirjautuminen");
  add(
    "p",
    "Tarvitset tunnistussovelluksen. Tallenna luonnos ennen jatkamista. Käyttöönotto kirjaa sinut ulos.",
  );
  const proof = add("input", "", add("label", "Nykyinen salasana"));
  proof.type = "password";
  proof.autocomplete = "current-password";
  action("Aloita käyttöönotto", async () => {
    const version = generation;
    const data = await post("/mfa/start", { password: proof.value });
    if (version !== generation || !panel.open) return;
    openPanel("Lisää tunnistussovellukseen");
    add(
      "p",
      "Syötä avain tunnistussovellukseen käsin. Valitse aikaperusteinen koodi. Älä jaa avainta.",
    );
    add("strong", data.seed);
    const code = add("input", "", add("label", "Kuusinumeroinen koodi"));
    code.inputMode = "numeric";
    code.maxLength = 6;
    action("Vahvista ja kirjaudu ulos", async () => {
      try {
        await post("/mfa/confirm", { otp: code.value.trim() });
        location.replace("/#mfa-enabled");
        location.reload();
      } catch {
        openPanel("Vahvistus epäonnistui");
        add("p", "Aloita käyttöönotto uudelleen uudella avaimella.");
      }
    });
  });
};
initSignIn();

byId("diagnostics").onclick = () =>
  view(
    "Haun toiminta",
    "/diagnostics",
    {},
    ({ keyword_only, busy, strands, counts: c }) => {
      add(
        "h3",
        keyword_only
          ? "Kevyt haku · Ollama pois käytöstä"
          : "Sanahaku ja tarvittaessa paikallinen Ollama",
      );
      if (!keyword_only && strands)
        add(
          "p",
          "Strands valittu · käynnistyneitä työnkulkuja " + (c.graphs || 0),
        );
      if (!keyword_only)
        add(
          "p",
          busy
            ? "Mallihaku käynnissä."
            : "Mallihaku vapaa. Mallien saatavuutta ei ole tarkistettu.",
        );
      add(
        "small",
        "Palvelinprosessin käynnistyksestä alkaen. Päivitä avaamalla näkymä uudelleen.",
      );
      add("h3", "Chatin haut · " + (c.queries || 0));
      if (c.queries)
        add(
          "p",
          "Keskimääräinen hakuaika " + Math.round(c.ms / c.queries) + " ms",
        );
      for (const [key, label] of Object.entries({
        keyword: "Sanahaku löysi ohjeen",
        semantic: "Qwen hyväksyi ohjeen",
        dialog: "Tarkennus tai siirto lomakkeelle",
        miss: "Sanahaku ilman osumaa",
        weak: "Epäselvä vektoriosuma",
        rejected: "Qwen ei vahvistanut osumaa",
        busy: "Malli varattu",
        error: "Mallihaku epäonnistui",
      }))
        add("p", label + " · " + (c[key] || 0));
      add("h3", "Ollaman kutsuyritykset");
      add("p", "qwen3-embedding:0.6b · " + (c.embed || 0));
      add("p", "qwen2.5:3b · " + (c.chat || 0));
      add(
        "small",
        "Yksi haku voi vaatia useita kutsuja. Mittareihin ei tallenneta kysymyksiä tai käyttäjätunnuksia.",
      );
    },
  );
