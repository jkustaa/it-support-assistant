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
  fields = ["issue", "impact", "attempted"].map(byId);
const main = document.querySelector("main"),
  nav = document.querySelector("nav");
let key = "",
  editing = null,
  draft = ["", "", ""],
  saved = false,
  browsing = false,
  cursor;
let pending = false,
  idle;
function touch() {
  clearTimeout(idle);
  if (key) idle = setTimeout(() => location.reload(), 15 * 60 * 1000);
}
document.addEventListener("keydown", touch);
document.addEventListener("pointerdown", touch);
login.onsubmit = async (e) => {
  e.preventDefault();
  key = secret.value.trim();
  secret.value = "";
  try {
    await post("/unlock", {});
    gate.hidden = true;
    main.hidden = nav.hidden = false;
    show(false);
    touch();
  } catch {
    key = "";
    notice.textContent = "Tarkista avain ja palvelimen tila.";
  }
};
lock.onclick = () => location.reload();
async function post(path, data) {
  const response = await fetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + key,
    },
    body: JSON.stringify(data),
  });
  if (!response.ok) throw Error(String(response.status));
  return response.json();
}
function bubble(text, style = "") {
  const p = document.createElement("p");
  p.textContent = text;
  p.className = style;
  logBox.append(p);
  logBox.scrollTop = logBox.scrollHeight;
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
  const text = msg.value.trim();
  if (!text || send.disabled) return;
  examples.remove();
  if (!messages.length && !issue.value && !saved) issue.value = text;
  messages.push(text);
  msg.value = "";
  bubble(text, "me");
  send.disabled = true;
  busy.textContent = "Haen ohjeita ja odotan Ollamaa…";
  try {
    const data = await post("/chat", { history: messages.slice(-8) });
    bubble(data.answer);
    for (const [key, title, solution] of data.sources)
      bubble(key + " · " + title + "\n" + solution, "source");
  } catch {
    bubble("Yhteys paikalliseen palvelimeen epäonnistui.");
  } finally {
    busy.textContent = "";
    send.disabled = false;
  }
};
const values = () => fields.map((f) => f.value);
function fill(data, readonly = false) {
  fields.forEach((f, i) => {
    f.value = data[i];
    f.readOnly = readonly;
  });
  save.disabled = readonly;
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
    ? "Avaa pyyntö luettelosta tarkastelua ja muokkaamista varten."
    : draftHint;
  save.textContent = list ? "Tallenna muutokset" : "Tallenna paikallisesti";
  fill(list ? ["", "", ""] : draft, Boolean(!list && saved));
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
    const data = await post("/tickets", append ? { before: cursor } : {});
    if (!data.items.length && !append)
      items.textContent = "Ei tallennettuja tukipyyntöjä.";
    for (const [id, date, title] of data.items) {
      const b = document.createElement("button"),
        meta = document.createElement("small");
      meta.textContent = "#" + id + " · " + date;
      b.append(meta, title);
      b.onclick = async () => {
        if (!discard()) return;
        pending = true;
        try {
          editing = { ...(await post("/ticket", { id })), id };
          for (const row of items.children)
            row.classList.toggle("active", row === b);
          heading.textContent = "Tukipyyntö #" + id;
          hint.textContent =
            "Luotu " + date + " UTC · Versio " + editing.revision;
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
refresh.onclick = () => {
  if (discard()) {
    show(true);
    loadList();
  }
};
more.onclick = () => loadList(true);
ticket.onsubmit = async (e) => {
  e.preventDefault();
  if (save.disabled || pending || (browsing && !editing)) return;
  if (values().some((v) => !v.trim())) {
    result.textContent = "Täytä kaikki kentät.";
    return;
  }
  if (
    !confirm(
      editing
        ? "Tallennetaanko muutokset pyyntöön #" + editing.id + "?"
        : "Tallennetaanko tiedot paikallisesti?",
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
      saved = "Tallennettu numerolla #" + data.id + ". Pyyntöä ei lähetetty.";
      result.textContent = saved;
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
resetChat.onclick = () => {
  if (pending || send.disabled) return;
  if (
    !saved &&
    (messages.length || values().some(Boolean)) &&
    !confirm("Hylätäänkö keskustelu ja luonnos?")
  )
    return;
  saved = false;
  messages.length = 0;
  draft = ["", "", ""];
  logBox.querySelectorAll("p:not(:first-of-type)").forEach((p) => p.remove());
  logBox.append(examples);
  msg.value = "";
  show(false);
};
