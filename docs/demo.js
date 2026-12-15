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
  return async function api(route, d = {}) {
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
          { created: at(0), actor: me, action: "Pyyntö luotu", note: "" },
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
  const main = document.getElementById("workspace");
  mountDesk(main, simulation(), true);
  document.getElementById("reset").onclick = () => {
    if (confirm("Palautetaanko alkuperäiset esimerkit?")) location.reload();
  };
}
