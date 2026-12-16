"use strict";
function remaining(hours) {
  if (hours < 0) return "Myöhässä";
  const minutes = Math.ceil(hours * 60);
  if (minutes < 60) return minutes + " min jäljellä";
  return (
    Math.floor(minutes / 60) +
    " h " +
    (minutes % 60 ? (minutes % 60) + " min " : "") +
    "jäljellä"
  );
}
if (typeof module !== "undefined") module.exports = remaining;
function mountDesk(host, api, demo = false) {
  const root = host.shadowRoot || host.attachShadow({ mode: "open" });
  root.replaceChildren();
  function el(p, t, s = "", c = "") {
    const n = document.createElement(t);
    n.className = c;
    n.textContent = s;
    p.append(n);
    return n;
  }
  el(root, "link").rel = "stylesheet";
  root.firstChild.href = "desk.css";
  const page = el(root, "div"),
    msg = el(root, "div", "", "message");
  msg.role = "status";
  let data,
    assets = false,
    filter = 0,
    q = "",
    dirty = false,
    busy = false,
    list,
    detail;
  const solved = "Ratkaistu",
    priorities = ["P1", "P2", "P3", "P4"];
  const leave = () =>
    !busy && (!dirty || confirm("Hylätäänkö tallentamattomat muutokset?"));
  function btn(p, s, fn, c = "") {
    let b = el(p, "button", s, c);
    b.type = "button";
    b.onclick = fn;
    return b;
  }
  function field(p, label, v = "", options = null, max = 2000) {
    const l = el(p, "label", label),
      f = el(l, options ? "select" : max > 100 ? "textarea" : "input");
    if (options)
      for (const o of new Set([...options, v]))
        f.add(new Option(o || "Ei valittu", o));
    else f.maxLength = max;
    f.value = v;
    f.oninput = () => (dirty = true);
    return f;
  }
  async function run(fn) {
    if (busy) return;
    busy = page.inert = true;
    msg.textContent = "";
    try {
      await fn();
    } catch (e) {
      msg.textContent =
        e.message === "409"
          ? "Tieto muuttui tai tunnus on varattu. Tarkista tiedot ja avaa kohde uudelleen."
          : e.message === "400"
            ? "Tarkista kentät ja valinnat."
            : "Tietojen haku tai tallennus epäonnistui. Tarkista yhteys ja kirjautuminen.";
    } finally {
      busy = page.inert = false;
    }
  }
  function sla(t) {
    const hours =
      [4, 12, 48, 120][priorities.indexOf(t.priority)] -
      (Date.now() - Date.parse(t.created_at.replace(" ", "T") + "Z")) / 3600000;
    return hours;
  }
  const groups = [
    ["Avoimet", (t) => t.state !== solved],
    ["Tavoite ylitetty", (t) => t.state !== solved && sla(t) < 0],
    ["Omalla vastuulla", (t) => t.state !== solved && t.assigned === data.me],
    ["Ratkaistut", (t) => t.state === solved],
    ["Kaikki pyynnöt", () => true],
  ];
  function change(a, i = 4, key) {
    if (!leave()) return;
    assets = a;
    filter = i;
    q = "";
    render(key);
  }
  function render(key, loaded) {
    dirty = false;
    page.replaceChildren();
    const task = data.tickets.find((t) => t.id === 1048);
    if (demo) {
      const box = el(page, "section", "", "guide"),
        copy = el(box, "div");
      const done = task.state === solved,
        started = task.assigned === data.me && task.state === "Työn alla";
      el(copy, "small", "KIDEPOLKU OY   /   IT-TUKI   ·   " + data.me);
      el(
        copy,
        "h1",
        done
          ? "Etäyhteyspyyntö ratkaistu"
          : started
            ? "2 / 2   Kirjaa ratkaisu"
            : "1 / 2   Ota etäyhteyspyyntö vastuullesi",
      );
      el(
        copy,
        "div",
        done
          ? "Tarkista tapahtumat tai kokeile laitehallintaa."
          : started
            ? "Tarkista LT-014 ja muokkaa mallivastausta. Viimeistele valitsemalla Tallenna muutokset."
            : "Kokeile tukihenkilön työtä kahdessa minuutissa. Aloita pyynnöstä #1048.",
      );
      btn(
        box,
        done
          ? "Näytä tapahtumat"
          : started
            ? "Täytä malliratkaisu"
            : "Ota #1048 työn alle",
        () => {
          if (!leave()) return;
          run(async () => {
            const t = await api("/case", { id: 1048 });
            if (t.revision !== task.revision) throw Error("409");
            if (!started && !done)
              return save("/update", {
                ...t,
                assigned: data.me,
                state: "Työn alla",
                note: "",
              });
            assets = false;
            filter = 4;
            q = "";
            render(1048, t);
            ticket(t, started);
            (done
              ? detail.lastChild
              : detail.querySelector("textarea")
            ).scrollIntoView({ block: "center" });
          });
        },
        "primary",
      );
    } else el(page, "h1", "Hallintapaneeli");
    const stats = el(page, "div", "", "stats");
    groups.slice(0, 4).forEach(([name, test], i) => {
      const b = btn(
        stats,
        name,
        () => change(false, i),
        !assets && filter === i ? "active" : "",
      );
      el(b, "strong", String(data.tickets.filter(test).length));
    });
    const bar = el(page, "div", "", "bar");
    btn(bar, "Tukipyynnöt", () => change(false), assets ? "" : "tab");
    btn(bar, "Laitteet", () => change(true), assets ? "tab" : "");
    btn(
      bar,
      assets ? "+ Lisää laite" : "+ Uusi pyyntö",
      () => select(null, true),
      "primary",
    );
    const grid = el(page, "div", "", "grid"),
      left = el(grid, "section");
    const search = el(left, "input");
    search.type = "search";
    search.placeholder = assets
      ? "Hae laitetta"
      : "Hae jonosta nimellä, numerolla tai aiheella";
    search.setAttribute("aria-label", search.placeholder);
    search.oninput = () => {
      q = search.value.toLowerCase();
      draw();
    };
    list = el(left, "div", "", "list");
    detail = el(grid, "section", "", "detail");
    const first = draw(key);
    if (loaded) ticket(loaded);
    else if (first && assets) asset(data.devices.find((x) => x.tag === first));
    else if (first) select(first, false);
    else
      el(detail, "p", "Ei kohteita. Vaihda suodatinta tai lisää uusi kohde.");
  }
  function draw(key = detail.dataset.key) {
    list.replaceChildren();
    let first;
    el(list, "h3", assets ? "Laiterekisteri" : groups[filter][0]);
    for (const t of assets
      ? data.devices
      : data.tickets.filter(groups[filter][1])) {
      const id = assets ? t.tag : t.id;
      if (
        !(
          assets
            ? [id, t.model, t.location, t.status]
            : ["#" + id, t.issue, t.assigned, t.device, t.priority, t.state]
        )
          .join(" ")
          .toLowerCase()
          .includes(q)
      )
        continue;
      first ??= id;
      const b = btn(list, "", () => select(id, true), "item");
      b.dataset.key = id;
      if (String(id) === String(key)) b.classList.add("active");
      const line = el(b, "div", "", "line");
      if (!assets) el(line, "span", t.priority, t.priority);
      el(line, "small", assets ? id : "#" + id + " · " + t.state);
      if (!assets && t.state !== solved) {
        const h = sla(t);
        el(line, "small", remaining(h), h < 0 ? "late" : "");
      }
      el(b, "b", assets ? t.model : t.issue);
      el(
        b,
        "small",
        assets
          ? t.location + " · " + t.status
          : t.assigned || "Ei vastuuhenkilöä",
      );
    }
    if (first === undefined) el(list, "p", "Ei osumia.");
    return key ?? first;
  }
  function select(id, scroll) {
    if (!leave()) return;
    const show = (t) => {
      dirty = false;
      detail.dataset.key = id ?? "";
      draw();
      if (assets) asset(t);
      else ticket(t);
      if (scroll && matchMedia("(max-width:760px)").matches)
        detail.scrollIntoView();
    };
    if (assets) show(data.devices.find((x) => x.tag === id));
    else if (id) run(async () => show(await api("/case", { id })));
    else show();
  }
  async function save(route, payload) {
    const res = await api(route, { ...payload, confirmed: true });
    dirty = false;
    data = await api("/desk", {});
    q = "";
    filter = 4;
    render(
      res.id ?? res.tag,
      res.id ? await api("/case", { id: res.id }) : null,
    );
    if (demo && res.id === 1048 && payload.state === solved)
      page.scrollIntoView();
    msg.textContent = "Tallennettu" + (demo ? " esittelyyn." : ".");
    setTimeout(() => {
      if (msg.textContent.startsWith("Tallennettu")) msg.textContent = "";
    }, 2600);
  }
  function submit(label, fn) {
    btn(
      detail,
      label,
      () => {
        const d = fn();
        if (d) run(() => save(...d));
      },
      "primary",
    );
  }
  function asset(t = {}) {
    detail.replaceChildren();
    el(detail, "h2", t.tag || "Lisää laite");
    const tag = field(detail, "Laitetunnus (esim. LT-015)", t.tag, null, 24);
    tag.disabled = !!t.tag;
    const model = field(detail, "Malli", t.model, null, 100),
      location = field(detail, "Sijainti", t.location, null, 80),
      status = field(detail, "Tila", t.status || "Käytössä", [
        "Käytössä",
        "Varalla",
        "Huollossa",
        "Poistettu",
      ]);
    submit("Tallenna laite", () => {
      const id = tag.value.trim().toUpperCase();
      if (
        !/^[A-Z0-9][A-Z0-9-]{1,23}$/.test(id) ||
        !model.value.trim() ||
        !location.value.trim()
      )
        return alert(
          "Täytä kaikki kentät. Käytä tunnuksessa 2–24 merkkiä (A–Z, numerot ja väliviiva).",
        );
      return [
        "/asset",
        {
          ...t,
          tag: id,
          model: model.value,
          location: location.value,
          status: status.value,
        },
      ];
    });
    if (t.tag) {
      el(detail, "h3", "Liitetyt pyynnöt");
      for (const r of data.tickets.filter((x) => x.device === t.tag))
        btn(detail, "#" + r.id + " · " + r.issue, () => change(false, 4, r.id));
    }
  }
  function ticket(t, sample = false) {
    detail.replaceChildren();
    if (!t) {
      el(detail, "h2", "Uusi tukipyyntö");
      const fields = ["Ongelma", "Vaikutus", "Mitä on jo kokeiltu?"].map((s) =>
          field(detail, s),
        ),
        p = field(detail, "Prioriteetti", "P3", priorities);
      submit("Tallenna pyyntö", () => {
        const [issue, impact, attempted] = fields.map((f) => f.value.trim());
        if (!issue || !impact || !attempted)
          return alert("Täytä kaikki kentät.");
        return ["/save", { issue, impact, attempted, priority: p.value }];
      });
      return;
    }
    detail.dataset.key = t.id;
    el(detail, "small", "#" + t.id + "   /   " + t.created_at + " UTC");
    el(detail, "h2", t.issue);
    for (const [label, value] of [
      ["Vaikutus", t.impact],
      ["Kokeiltu", t.attempted],
    ]) {
      const p = el(detail, "p");
      el(p, "b", label + "  ");
      p.append(value);
    }
    if (t.state !== solved) {
      const ids = new Set(bundledMatches(t.issue).map(([id]) => id));
      const similar = data.tickets.filter(
        (r) =>
          r.id !== t.id &&
          r.state !== solved &&
          Math.abs(
            Date.parse(r.created_at.replace(" ", "T") + "Z") -
              Date.parse(t.created_at.replace(" ", "T") + "Z"),
          ) <= 86400000 &&
          ((t.device && t.device === r.device) ||
            r.issue.toLowerCase() === t.issue.toLowerCase() ||
            bundledMatches(r.issue).some(([id]) => ids.has(id))),
      );
      if (similar.length) {
        const related = el(detail, "div", "", "info");
        el(related, "b", "Mahdollisesti sama ongelma · " + similar.length);
        el(
          related,
          "div",
          "Avoimet pyynnöt enintään vuorokauden välein. Tarkista yhteys ennen toimenpiteitä.",
        );
        for (const r of similar.slice(0, 5))
          btn(related, "#" + r.id + " · " + r.issue, () =>
            change(false, 4, r.id),
          );
      }
    }
    const row = el(detail, "div", "", "fields"),
      owner = field(row, "Vastuuhenkilö", t.assigned, ["", ...data.staff]),
      state = field(row, "Tila", t.state, [
        "Uusi",
        "Työn alla",
        "Odottaa",
        solved,
      ]),
      priority = field(row, "Prioriteetti", t.priority, priorities),
      device = field(row, "Laite", t.device, [
        "",
        ...data.devices
          .filter((x) => x.status !== "Poistettu")
          .map((x) => x.tag),
      ]);
    const info = el(detail, "p", "", "info");
    device.onchange = () => {
      const d = data.devices.find((x) => x.tag === device.value);
      info.textContent = d ? [d.model, d.location, d.status].join(" · ") : "";
    };
    device.onchange();
    const note = field(
        detail,
        "Sisäinen muistiinpano (vain IT-tuki ja ylläpito)",
        "",
        null,
        1200,
      ),
      resolution = field(detail, "Ratkaisu käyttäjälle", t.resolution);
    if (sample) {
      dirty = true;
      state.value = solved;
      note.value = "LT-014: VPN-profiili päivitetty etätuessa.";
      resolution.value =
        "Päivitimme etäyhteyden asetukset. Testasimme yhdessä, että tarjousaineisto avautuu.";
    }
    state.onchange = () =>
      (resolution.parentNode.hidden = state.value !== solved);
    state.onchange();
    submit("Tallenna muutokset", () => {
      const closed = state.value === solved;
      if (closed && !resolution.value.trim())
        return alert("Kirjaa ratkaisu käyttäjälle.");
      if (
        !closed &&
        t.resolution &&
        !confirm("Avaaminen poistaa aiemman ratkaisun. Jatketaanko?")
      )
        return;
      return [
        "/update",
        {
          id: t.id,
          revision: t.revision,
          issue: t.issue,
          impact: t.impact,
          attempted: t.attempted,
          priority: priority.value,
          state: state.value,
          assigned: owner.value,
          device: device.value,
          note: note.value,
          resolution: closed ? resolution.value.trim() : "",
        },
      ];
    });
    const history = el(detail, "div");
    el(history, "h3", "Tapahtumat");
    for (const e of t.events) {
      const r = el(history, "article");
      el(r, "small", e.created + " UTC · " + e.actor);
      el(r, "div", e.action);
      if (e.note) el(r, "p", e.note);
    }
  }
  run(async () => {
    data = await api("/desk", {});
    const id = data.tickets.find(groups[filter][1])?.id;
    render(id, id ? await api("/case", { id }) : null);
  });
  return leave;
}
