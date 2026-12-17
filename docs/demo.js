"use strict";
// Synthetic fixtures only. The public page has no API, storage or telemetry.
function simulation() {
  const staff = ["Aino", "Eeli", "Noora"],
    me = staff[0];
  const at = (h) =>
    new Date(Date.now() - h * 3600000)
      .toISOString()
      .slice(0, 19)
      .replace("T", " ");
  const devices = [
    ["LT-014", "Kannettava · 14 tuumaa", "Turku · Myynti", "Käytössä"],
    ["PR-003", "Verkkotulostin", "Varasto · Lähettämö", "Käytössä"],
    ["AP-006", "Langaton tukiasema", "Tampere · 2. kerros", "Huollossa"],
    ["AV-002", "Kokouskamera", "Neuvotteluhuone Aava", "Käytössä"],
    ["LT-021", "Kannettava · 15 tuumaa", "Turku · IT-tuki", "Varalla"],
    ["DK-008", "USB-C-telakka", "Turku · Talous", "Käytössä"],
  ].map(([tag, model, location, status]) => ({
    tag,
    model,
    location,
    status,
    revision: 1,
  }));
  const cases = [
    [
      "Etäyhteys ei muodostu",
      "P2",
      "Uusi",
      1.5,
      "",
      "LT-014",
      "Myyntitiimin tarjousaineisto ei avaudu kotitoimistolta.",
      "Internet toimii. VPN-sovellus on käynnistetty uudelleen.",
    ],
    [
      "Lähetystarrat jäävät jonoon",
      "P1",
      "Työn alla",
      2,
      "Noora",
      "PR-003",
      "Lähettämön työ on pysähtynyt.",
      "Tulostimen tila tarkistettu.",
    ],
    [
      "Wi-Fi katkeaa toisessa kerroksessa",
      "P2",
      "Odottaa",
      15,
      "Eeli",
      "AP-006",
      "Kaksi kokoushuonetta ilman yhteyttä.",
      "Varayhteys järjestetty.",
    ],
    [
      "Kameran kuva puuttuu",
      "P3",
      "Uusi",
      5,
      "",
      "AV-002",
      "Etäpalaverissa ei näy kuvaa.",
      "Sovellus käynnistetty uudelleen.",
    ],
    [
      "Kalenterin jakaminen",
      "P4",
      "Uusi",
      21,
      "",
      "",
      "Uusi tiimi tarvitsee yhteisen kalenterin.",
      "Käyttöoikeudet tarkistettu.",
    ],
    [
      "Toinen näyttö jää pimeäksi",
      "P3",
      "Työn alla",
      27,
      "Aino",
      "DK-008",
      "Yksi työpiste käytössä yhdellä näytöllä.",
      "Kaapeli vaihdettu.",
    ],
    [
      "Testipuhelun ääni ei kuulu",
      "P3",
      "Ratkaistu",
      29,
      "Eeli",
      "LT-014",
      "Yksi käyttäjä ei kuule ääntä.",
      "Kuulokkeet kytketty.",
      "Vaihdettu äänilaite ja tarkistettu testipuhelu.",
    ],
    [
      "Työaseman päivitys",
      "P4",
      "Ratkaistu",
      33,
      "Aino",
      "LT-021",
      "Varakone tarvitaan perehdytykseen.",
      "Tarkistettu vapaa levytila.",
      "Päivitys ja uudelleenkäynnistys tehty.",
    ],
    [
      "Skannaus ei käynnisty",
      "P2",
      "Ratkaistu",
      40,
      "Noora",
      "PR-003",
      "Laskujen käsittely viivästyy.",
      "Yhteys tarkistettu.",
      "Palautettu oikea skannausprofiili ja testattu.",
    ],
  ];
  if (typeof english !== "undefined" && english) {
    const samples = [
      [
        "Remote access failed",
        "Sales cannot open a proposal from home.",
        "Internet is working. Restarted the VPN app.",
      ],
      [
        "Shipping labels stuck in queue",
        "Dispatch is blocked.",
        "Checked printer status.",
      ],
      [
        "Wi-Fi drops on the second floor",
        "Two meeting rooms offline.",
        "Arranged a backup connection.",
      ],
      ["No camera image", "No video in meetings.", "Restarted the app."],
      [
        "Calendar sharing",
        "New team needs a shared calendar.",
        "Checked permissions.",
      ],
      [
        "Second monitor blank",
        "One workstation has only one display.",
        "Replaced cable.",
      ],
      [
        "No audio on test call",
        "One user cannot hear audio.",
        "Connected headphones.",
        "Changed audio device and verified the test call.",
      ],
      [
        "Workstation update",
        "Spare computer needed for onboarding.",
        "Checked disk space.",
        "Updated and restarted.",
      ],
      [
        "Scanner cannot start",
        "Invoice processing delayed.",
        "Checked connection.",
        "Restored the scanning profile and tested.",
      ],
    ];
    cases.forEach((row, i) => {
      const [issue, ...fields] = samples[i];
      row[0] = issue;
      row.splice(6, fields.length, ...fields);
    });
  }
  const tickets = cases.map(
    (
      [
        issue,
        priority,
        state,
        age,
        assigned,
        device,
        impact,
        attempted,
        resolution = "",
      ],
      i,
    ) => ({
      id: 1048 - i,
      issue,
      priority,
      state,
      assigned,
      device,
      impact,
      attempted,
      resolution,
      created_at: at(age),
      resolved_at: resolution ? at(age - (i === 8 ? 14 : 3)) : null,
      revision: 1,
      events: [
        {
          created: at(age),
          actor: "Palvelupiste",
          action: "Pyyntö luotu",
          note: "",
        },
      ],
    }),
  );
  const incidents = new Map();
  return async function api(route, d = {}) {
    if (route === "/incident" || route === "/incidents") {
      if (route === "/incident" && d.confirmed) {
        if (!d.phase) incidents.delete(d.service);
        else
          incidents.set(d.service, [
            d.service,
            d.phase,
            at(-d.hours),
            d.revision + 1,
          ]);
      }
      return { items: [...incidents.values()].filter((r) => r[2] > at(0)) };
    }
    const row = tickets.find((t) => t.id === d.id);
    if (route === "/desk")
      return structuredClone({ staff, me, devices, tickets });
    if (route === "/case" && row) return structuredClone(row);
    if (!d.confirmed) throw Error("400");
    if (route === "/asset") {
      const old = devices.find((x) => x.tag === d.tag);
      if (old?.revision !== d.revision) throw Error("409");
      const asset = {
        tag: d.tag,
        model: d.model,
        location: d.location,
        status: d.status,
        revision: (d.revision || 0) + 1,
      };
      if (old) Object.assign(old, asset);
      else devices.push(asset);
      return { tag: d.tag };
    }
    if (route === "/save") {
      const id = tickets[0].id + 1;
      tickets.unshift({
        id,
        issue: d.issue,
        impact: d.impact,
        attempted: d.attempted,
        priority: d.priority,
        state: "Uusi",
        created_at: at(0),
        resolved_at: null,
        assigned: "",
        device: "",
        resolution: "",
        revision: 1,
        events: [
          {
            created: at(0),
            actor: d.requester ? "Käyttäjä" : me,
            action: "Pyyntö luotu",
            note: "",
          },
        ],
      });
      return { id };
    }
    if (route === "/update" && row) {
      if (row.revision !== d.revision) throw Error("409");
      if (d.state === "Ratkaistu" && !d.resolution.trim()) throw Error("400");
      const changes = [];
      for (const [field, label] of [
        ["assigned", "Vastuu"],
        ["device", "Laite"],
        ["state", "Tila"],
        ["priority", "Prioriteetti"],
      ]) {
        if (row[field] !== d[field])
          changes.push(
            label + " " + (row[field] || "–") + " → " + (d[field] || "–"),
          );
        row[field] = d[field];
      }
      row.resolution = d.resolution;
      row.resolved_at =
        d.state === "Ratkaistu" ? row.resolved_at || at(0) : null;
      row.revision++;
      row.events.unshift({
        actor: me,
        created: at(0),
        action: changes.join(" · ") || "Sisäinen muistiinpano",
        note: d.note,
      });
      return { id: row.id };
    }
    throw Error("400");
  };
}
if (typeof module !== "undefined") module.exports = simulation;
else {
  const ratings = new Map();
  const api = simulation(),
    ids = [],
    seen = new Set(),
    $ = (id) => document.getElementById(id);
  let leave = () => true,
    first = "",
    misses = 0;
  const text = (parent, tag, value, style = "") => {
    const el = document.createElement(tag);
    el.className = style;
    el.textContent = value;
    parent.append(el);
    return el;
  };
  const say = (value, style) => text($("answer"), "p", value, style);
  const sensitive =
    /(?:@|https?:|\b(?:salasanani|token|password|bearer|api.key)\b|salasana\s*[:=]|(?:\d[ -]?){6})/iu;
  async function own() {
    $("own").replaceChildren();
    if (!ids.length)
      text(
        $("own"),
        "p",
        tr(
          "Sinulla ei ole vielä pyyntöjä. Kun vahvistat luonnoksen, näet täällä sen tilan ja tuen vastauksen.",
        ),
      );
    if (!ids.length) {
      const steps = text($("own"), "ol", "", "guideSteps");
      for (const line of [
        tr("Kokeile hakua tai tee pyyntö suoraan."),
        tr("Tarkista luonnos ja vahvista pyyntö."),
        tr("Vaihda IT-tukeen ja kirjaa ratkaisu."),
      ])
        text(steps, "li", line);
    }
    for (const id of ids) {
      const t = await api("/case", { id });
      const box = text($("own"), "section", "");
      text(box, "b", "#" + id + " · " + tr(t.state));
      text(box, "p", t.issue);
      if (t.resolution) text(box, "p", tr("IT-tuen vastaus: ") + t.resolution);
    }
  }
  const services = servicePanel($("services"), api, false);
  function mode(staff) {
    if (!$("workspace").hidden && !leave()) return;
    services.mode(staff);
    $("summary").hidden = !staff;
    $("summary").textContent = ratings.size
      ? tr("Tämän kokeilun palaute · ") +
        [...ratings]
          .map(
            ([key, counts]) =>
              key +
              tr(" hyödyllinen ") +
              counts[0] +
              tr(", ei auttanut ") +
              counts[1],
          )
          .join(" · ")
      : tr("Ei ohjepalautetta tässä kokeilussa.");
    $("self").hidden = staff;
    $("workspace").hidden = !staff;
    $("user").setAttribute("aria-pressed", String(!staff));
    $("staff").setAttribute("aria-pressed", String(staff));
    if (staff) leave = mountDesk($("workspace"), api, true);
    else own();
  }
  $("staff").onclick = () => mode(true);
  $("user").onclick = () => mode(false);
  function reset() {
    first = "";
    misses = 0;
    seen.clear();
    $("answer").replaceChildren();
    $("message").value = "";
    $("choices").hidden = $("clear").hidden = true;
    $("examples").hidden = $("ask").hidden = false;
    $("notice").textContent = "";
  }
  const clearHint = watchDraft($("issue"), seen, () => true);
  function draft() {
    $("answer").querySelector(".diagnose")?.remove();
    if ($("draft").hidden) {
      $("issue").value = first;
      $("notice").textContent = "";
    }
    $("answer").querySelector(".clarify")?.remove();
    $("draft").hidden = false;
    $("request").hidden = true;
    $("ask").hidden = $("choices").hidden = $("examples").hidden = true;
    $("direct").hidden = $("clear").hidden = true;
    $(first ? "impact" : "issue").focus();
  }
  function closeDraft() {
    clearHint();
    $("draft").reset();
    $("draft").hidden = true;
    $("request").hidden = $("direct").hidden = false;
    reset();
  }
  $("direct").onclick = draft;
  $("cancel").onclick = () => {
    if (confirm(tr("Hylätäänkö luonnos ja keskustelu?"))) closeDraft();
  };
  $("clear").onclick = () => {
    reset();
    $("message").focus();
  };
  $("ok").onclick = () => {
    reset();
    say(tr("Asia kunnossa. Keskustelu tyhjennettiin eikä pyyntöä luotu."));
  };
  $("help").onclick = draft;
  $("examples").onclick = (e) => {
    if (e.target.tagName === "BUTTON") {
      $("message").value = e.target.textContent;
      $("ask").requestSubmit();
    }
  };
  $("ask").onsubmit = (e) => {
    e.preventDefault();
    const raw = $("message").value.trim();
    if (!raw) return;
    if (sensitive.test(raw)) {
      say(tr("Poista mahdolliset tunnisteet ja salaisuudet ennen jatkamista."));
      return;
    }
    const q = raw
      .toLowerCase()
      .replace(/\s+/g, " ")
      .replace(/[.!?]+$/, "");
    $("message").value = "";
    $("examples").hidden = true;
    $("clear").hidden = false;
    if (
      first &&
      [
        "ei auttanut",
        "ei auta",
        "ei auttanu",
        "ei toimi",
        "ei vieläkään",
        "kokeilin jo",
        "ei toimi vieläkään",
      ].includes(q)
    )
      return draft();
    $("answer").querySelector(".diagnose")?.remove();
    const initial = !first;
    $("answer").querySelector(".clarify")?.remove();
    first ||= raw;
    say(raw, "mine");
    const hits = bundledMatches(raw);
    const clarified = !initial && misses === 1;
    if (clarified && hits.length) first = (first + " · " + raw).slice(0, 600);
    if (initial && !hits.length) {
      const tokens = new Set(q.match(/[\p{L}\d]+/gu) || []);
      const prompt = catalog.clarify.find(([terms]) =>
        terms.some((t) => tokens.has(t)),
      );
      if (prompt) {
        misses = 1;
        showPath($("answer"), ["demo", "search"], "clarify");
        const box = say(tr(prompt[1]), "clarify");
        choose(box, prompt[2], (v) => {
          $("message").value = v;
          $("ask").requestSubmit();
        });
        return;
      }
    }
    showPath($("answer"), ["demo", "search"], hits.length ? "keyword" : "miss");
    const fresh = hits.filter(([id]) => !seen.has(id));
    if (!fresh.length) {
      if (hits.length || ++misses >= 2) {
        say(tr("Siirrytään tukipyyntöön. Tarkista ongelman kuvaus."));
        return draft();
      }
      say(
        tr(
          "En löytänyt ohjetta. Kerro laitteen tai sovelluksen nimi tai tee tukipyyntö.",
        ),
      );
      return;
    }
    misses = 0;
    $("choices").hidden = false;
    for (const [id, title, , body] of fresh.slice(0, 2)) {
      seen.add(id);
      const box = say(id + " · " + title + "\n" + body);
      const why = document.createElement("small");
      why.textContent = tr(" Osuma löytyi hakusanoilla ilman kielimallia.");
      box.append(why);
      if (hits.length === 1 && seen.size === 1 && (initial || clarified))
        diagnostic(
          id,
          box,
          say,
          clarified,
          (note) => {
            $("tried").value = note;
            draft();
          },
          () => $("ok").click(),
        );
      rateArticle(box, id, (helpful) => {
        const counts = ratings.get(id) || [0, 0];
        counts[helpful ? 0 : 1]++;
        ratings.set(id, counts);
      });
    }
  };
  $("draft").onsubmit = async (e) => {
    e.preventDefault();
    const fields = ["issue", "impact", "tried"].map((k) => $(k).value.trim());
    if (fields.some((s) => !s || sensitive.test(s))) {
      $("notice").textContent = tr("Täytä kaikki kentät ja poista tunnisteet.");
      return;
    }
    const [issue, impact, attempted] = fields;
    const result = await api("/save", {
      issue,
      impact,
      attempted,
      priority: "P3",
      requester: true,
      confirmed: true,
    });
    ids.unshift(result.id);
    closeDraft();
    await own();
    $("notice").textContent =
      tr("Pyyntö #") +
      result.id +
      tr(" luotiin esittelyyn. Vaihda IT-tukeen ja avaa pyyntö työjonosta.");
    $("request").scrollIntoView({ block: "nearest" });
  };
  own();
  $("reset").onclick = () => {
    if (confirm(tr("Palautetaanko alkuperäiset esimerkit?"))) location.reload();
  };
}
