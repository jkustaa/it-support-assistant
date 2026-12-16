"use strict";
// Only load this module in the authenticated application, never in the demo.
function downloadFile(bytes, type, name) {
  const link = document.createElement("a");
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
const codec = new TextEncoder();
async function packKey(pass, salt) {
  const key = await crypto.subtle.importKey(
    "raw",
    codec.encode(pass),
    "PBKDF2",
    false,
    ["deriveKey"],
  );
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", iterations: 600000, salt },
    key,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}
async function seal(data, pass) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encrypted = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    await packKey(pass, salt),
    codec.encode(JSON.stringify(data)),
  );
  return new Blob(["ITKB1", salt, iv, encrypted]);
}
async function unseal(file, pass) {
  if (!file || file.size < 50 || file.size > 51000) throw Error();
  const bytes = new Uint8Array(await file.arrayBuffer());
  const decoder = new TextDecoder("utf-8", { fatal: true });
  if (decoder.decode(bytes.slice(0, 5)) !== "ITKB1") throw Error();
  const raw = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: bytes.slice(21, 33) },
    await packKey(pass, bytes.slice(5, 21)),
    bytes.slice(33),
  );
  return JSON.parse(decoder.decode(raw));
}
function transferPanel(data) {
  const capabilities = data.transfer;
  if (!capabilities?.send && !capabilities?.receive) return;
  action(tr("Ohjeiden siirto"), () => {
    const request = openPanel(tr("Ohjeiden siirto"));
    add(
      "small",
      tr(
        "Käytä erillistä vähintään 16 merkin salasanaa. Toimita se eri kanavalla kuin paketti. Älä käytä kirjautumissalasanaa.",
      ),
    );
    const input = (label, type) => {
      const node = add("input", "", add("label", label));
      node.type = type;
      node.autocomplete = "off";
      return node;
    };
    const check = (title, body) => {
      const label = add("label", "");
      label.className = "choice";
      const select = add("input", "", label);
      select.type = "checkbox";
      label.append(title);
      add("p", body);
      return select;
    };
    if (capabilities.receive) {
      add("h3", tr("Vastaanota allekirjoitettu paketti"));
      const upload = input(tr("Ohjepaketti"), "file");
      upload.accept = ".itkb";
      const secret = input(tr("Paketin salasana"), "password");
      action(tr("Tarkista allekirjoitus ja sisältö"), async () => {
        const pass = secret.value;
        secret.value = "";
        try {
          const pack = await unseal(upload.files[0], pass);
          if (request !== generation) return;
          const review = await post("/pack-review", { package: pack });
          if (request !== generation) return;
          const screen = openPanel(tr("Hyväksy ohjeet"));
          add("small", tr("Luotettu allekirjoitusavain · ") + review.sender);
          add(
            "p",
            tr(
              "Tarkista jokainen ohje. Hyväksy vain kaikille kirjautuneille sopivat ohjeet. Valinta on voimassa 10 minuuttia.",
            ),
          );
          const choices = review.rows.map((r) =>
            check(
              r.title,
              r.keywords +
                tr(" · Vanhenee ") +
                r.expires +
                " UTC\n" +
                r.solution,
            ),
          );
          action(tr("Hyväksy valitut ohjeet"), async () => {
            const selection = choices.flatMap((c, i) => (c.checked ? [i] : []));
            if (!selection.length) {
              statusLine.textContent = tr("Valitse vähintään yksi ohje.");
              return;
            }
            if (
              !confirm(
                tr("Lisätäänkö tarkistetut ohjeet kaikille käyttäjille?"),
              )
            )
              return;
            const result = await post("/pack-accept", {
              package: pack,
              selection,
              receipt: review.receipt,
              stamp: review.stamp,
              confirmed: true,
            });
            if (screen === generation) {
              openPanel(tr("Ohjeet tuotu"));
              add("p", tr("Lisättyjä ohjeita ") + result.count);
            }
          }).className = "primary";
        } catch {
          if (request === generation)
            statusLine.textContent = tr(
              "Pakettia ei hyväksytty. Tarkista tiedosto, salasana, voimassaolo ja lähettäjän luottamus.",
            );
        }
      });
    }
    if (capabilities.send) {
      add("h3", tr("Jaa hyväksyttyjä lisäohjeita"));
      add(
        "small",
        tr(
          "Valitse 1–20 ohjetta. Vienti sisältää otsikon, hakusanat, ratkaisun ja vanhenemispäivän. Tarkista jakamisoikeus.",
        ),
      );
      const choices = data.cards
        .filter((r) => !r[6])
        .map(([id, title, , , solution, expires, , keywords]) => [
          id,
          check(title, keywords + " · " + expires + " UTC\n" + solution),
        ]);
      if (!choices.length) {
        add("p", tr("Ei voimassa olevia lisäohjeita."));
        return;
      }
      const password = input(tr("Uusi pakettisalasana"), "password");
      const again = input(tr("Vahvista pakettisalasana"), "password");
      action(tr("Lataa salattu paketti"), async () => {
        const pass = password.value,
          ids = choices.filter(([, c]) => c.checked).map(([id]) => id);
        if (
          !ids.length ||
          ids.length > 20 ||
          pass.trim().length < 16 ||
          pass !== again.value
        ) {
          statusLine.textContent = tr(
            "Tarkista ohjeiden määrä ja salasanojen pituus ja vastaavuus.",
          );
          return;
        }
        if (
          !confirm(
            tr("Vahvistatko jakamisoikeudet ja valittujen ohjeiden sisällön?"),
          )
        )
          return;
        password.value = again.value = "";
        const data = await post("/pack-export", { ids, confirmed: true });
        const sealed = await seal(data, pass);
        if (request === generation)
          downloadFile(sealed, "application/octet-stream", "ohjepaketti.itkb");
      });
    }
  });
}
function csvCell(value) {
  let s = String(value ?? "").replace(/[\r\n\t\u0000-\u001f]/g, " ");
  if (/^[\s\u200b-\u200f\ufeff]*[=+@\-＝＋＠－]/u.test(s)) s = "'" + s;
  return '"' + s.replaceAll('"', '""') + '"';
}
function renderReport(data) {
  const title = byId("brand").textContent + tr(" · Tukipyynnöt");
  const labels = [
    tr("Numero"),
    tr("Luotu UTC"),
    tr("Ongelma"),
    tr("Prioriteetti"),
    tr("Tila"),
    tr("Ratkaistu UTC"),
    tr("Ratkaisu"),
    tr("Palvelutaso"),
  ];
  const rows = data.items;
  if (!rows.length) {
    add("p", tr("Ei pyyntöjä valituilla rajauksilla."));
    return;
  }
  const note =
    rows.length +
    tr(" pyyntöä") +
    (data.more
      ? tr(" · Näytetään vain 200 uusinta. Rajaa hakua tarvittaessa.")
      : "");
  add("p", note);
  add(
    "small",
    tr(
      "Raportti sisältää ongelman ja ratkaisun. Säilytä ladattu tiedosto suojatussa paikassa. Sisäiset merkinnät eivät sisälly raporttiin.",
    ),
  );
  action(tr("Lataa CSV"), () => {
    const csv = [labels, ...rows]
      .map((row) => row.map(csvCell).join(";"))
      .join("\r\n");
    downloadFile("\ufeff" + csv, "text/csv;charset=utf-8", "tukipyynnot.csv");
  });
  action(tr("Tulosta tai tallenna PDF"), () => {
    const output = byId("printReport");
    output.replaceChildren();
    add("h1", title, output);
    add("div", note + " · " + new Date().toLocaleString("fi-FI"), output);
    for (const row of rows) {
      const card = add("div", "", output);
      card.className = "paper";
      add("h2", "#" + row[0] + " · " + row[3] + " · " + row[4], card);
      for (const i of [1, 2, 5, 6, 7])
        if (row[i]) add("p", labels[i] + " · " + row[i], card);
    }
    window.print();
  });
  for (const row of rows) {
    const preview = add("details", "");
    add(
      "summary",
      "#" + row[0] + " · " + row[4] + " · " + row[2].slice(0, 60),
      preview,
    );
    add("p", row[2] + "\n" + (row[6] || tr("Ei ratkaisua")), preview);
  }
}
window.addEventListener("afterprint", () =>
  byId("printReport").replaceChildren(),
);
