# Integraatioiden kokeilu · 1.6.0

Intel-Macilla käytä MCP:lle Dockeria ja Entraa varten Linux-testiympäristöä. [Lisäosien asennus ja rajoitukset](KAYTTO-14.md).

## Kokeile ensin käyttöliittymässä

Käynnistä paikallinen palvelu komennolla `./start.sh`. Valitse kirjautumissivulla **English** tai avaa [English](http://127.0.0.1:8765/?lang=en). Valitse tukihenkilönä **Hallintapaneeli → Integraation esikatselu**. Selainharjoituksessa valitse **IT-tuki**. Valitse julkinen ohje, esimerkiksi KB-005, ja paina **Jira** tai **ServiceNow**. Näet JSON-esimerkin. Esikatselu ei lähetä pyyntöä.

Kaikki kolme käyttötapaa rajoittuvat 24 mukana tulevaan julkiseen ohjeeseen. Simulaation kentät ovat havainnollistavia. Niiden yhteensopivuutta oman organisaation Jira- tai ServiceNow-kenttien kanssa ei ole testattu. Esimerkin otsikko tulee suomenkielisestä julkisesta lähteestä myös englanninkielisessä käyttöliittymässä.

## MCP paikallisena aliprosessina

Aja projektikansiossa `uv run --locked --inexact --extra mcp python bridge.py`. Prosessi odottaa [MCP-viestejä standardisyötteestä](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports). Se ei avaa HTTP-porttia. Asiakasohjelman käynnistyskomento voi olla myös seuraava. Vaihda hakemisto oman asennuksesi polkuun.

```json
{
  "mcpServers": {
    "support-public": {
      "command": "uv",
      "args": ["--directory", "/opt/it-support-assistant", "run", "--locked", "--inexact", "--extra", "mcp", "python", "bridge.py"]
    }
  }
}
```

| Työkalu | Syöte | Tulos |
| --- | --- | --- |
| list_guides | {} | Tunnisteet ja otsikot |
| read_guide | {"guide_id":"KB-001"} | Yhden ohjeen otsikko ja ratkaisu |
| simulate | {"target":"jira","guide_id":"KB-005"} | Simuloitu JSON, myös kohde servicenow tuettu |

MCP:n käyttöoikeus perustuu prosessin käynnistysoikeuteen. Älä anna asiakkaalle sovelluksen avaimia tai tarpeettomia ympäristömuuttujia. Ensiasennus voi ladata riippuvuuksia. Valmiissa ympäristössä voit käyttää suoraan sen Pythonia. Pikakäynnistys synkronoi .venv-ympäristön uudelleen. Käytä erillistä ympäristöä tai konttia jatkuvalle MCP-asiakkaalle.

## Docker Compose

[Peruspalvelun käyttöönotto](KAYTTO-05.md) sisältää oman tietokannan ja varmuuskopiot. Voit rakentaa ja ajaa pelkän MCP-palvelun seuraavasti.

```sh
docker compose -f compose.yaml -f compose.mcp.yaml build mcp
docker compose -f compose.yaml -f compose.mcp.yaml run --rm --no-deps -T mcp
```

MCP-kontti käyttää vain standardisyötettä ja -tulostetta. Se käynnistyy ilman verkkoa ja ilman pääsovelluksen tietokanta-, avain- tai varmuuskopiotaltiota. Palvelun tiedostojärjestelmä on vain luettava ja /tmp on tilapäinen. Kontin rakentaminen voi käyttää verkkoa. Dockerin työpöytäsovellus ja paikalliset mallit voivat yhdessä kuormittaa 8 Gt:n konetta, joten kokeile niitä erikseen.

## REST ja OpenAPI

REST on oletuksena suljettu. [OpenAPI 3.1 -kuvaus](openapi.json) on saatavilla myös polusta `/api/v1/openapi.json` API-tunnuksella. Rajapinta käyttää erillistä Bearer-tunnusta. [OpenAPI-määrittely](https://spec.openapis.org/oas/v3.1.0.html).

Luo testiä varten satunnainen tunnus ja tallenna se projektin ulkopuolelle suljettuun väliaikaishakemistoon. Pysäytä mahdollinen aikaisempi palvelin ensin. Tulosteessa näkyy vain hakemiston polku.

```sh
umask 077
export TOKEN_DIR="$(mktemp -d)"
printf '%s\n' "$TOKEN_DIR"
.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(36))' > "$TOKEN_DIR/token"
export SUPPORT_API_SHA256="$(.venv/bin/python -c 'import hashlib,sys; print(hashlib.sha256(sys.stdin.buffer.read().strip()).hexdigest())' < "$TOKEN_DIR/token")"
./start.sh
```

Aseta toiseen päätteeseen TOKEN_DIR-arvoksi ensimmäisen päätteen tulostama polku. Käytä vain luotettua paikallista palvelinta. Komento toimittaa otsakkeen curlille standardisyötteestä.

```sh
printf 'Authorization: Bearer %s\n' "$(cat "$TOKEN_DIR/token")" |
  curl -fsS -H @- http://127.0.0.1:8765/api/v1/guides/KB-005
printf 'Authorization: Bearer %s\n' "$(cat "$TOKEN_DIR/token")" |
  curl -fsS -H @- --json '{"target":"servicenow","guide_id":"KB-005"}' http://127.0.0.1:8765/api/v1/simulations
```

- GET /api/v1/guides luettelee julkiset ohjeet. GET /api/v1/guides/{id} palauttaa yhden ohjeen.
- POST /api/v1/simulations hyväksyy vain target- ja guide_id-kentät. Pyynnön enimmäiskoko on 512 tavua.
- Suljettu rajapinta palauttaa 404. Väärä tai puuttuva tunnus palauttaa 401, virheellinen simulaatiosyöte 400.
- Poista kokeilun jälkeen testiavaintiedosto, suorita `unset SUPPORT_API_SHA256` ja käynnistä palvelu uudelleen. Palvelimella käytä salaisuuksien hallintaa, HTTPS:ää, verkkorajausta ja kutsumäärän rajoitusta. Älä lokita Authorization-otsaketta. Yhteinen testitunnus ei yksilöi kutsujia.

## Microsoft Entra ID

Tee ensin [Entra-perusasetukset](PALVELIN.md). Valinnainen `SUPPORT_ENTRA_REQUIRED_ROLE=Support.Access` edellyttää täsmälleen tätä sovellusroolia varmennetun ID-tokenin [roles-taulukossa](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference). Määritä rooli sovellukselle Microsoft Entrassa ja anna se koekäyttäjälle ennen vaatimuksen kytkemistä. Varmista erillinen paikallinen ylläpitopääsy.

Rooli toimii kirjautumisen lisäehtona. Palvelin tarkistaa edelleen paikallisen tilin ja sen oikeudet. Puuttuva tai väärä rooli estää uuden Entra-kirjautumisen. Jo avattua istuntoa ei arvioida jatkuvasti uudelleen. Paikallinen kirjautuminen säilyy ennallaan. Oikeaa organisaatiota ei käytetty testeissä.

## Alertmanager

Käytä yhden käyttäjän luotettua konetta ja paikallista Docker Desktopia. Sijoita [Lab](https://github.com/jkustaa/enterprise-infrastructure-lab/blob/main/WEBHOOK.md) ja Assistant rinnakkaisiin kansioihin niiden alkuperäisillä nimillä. Asenna Assistantin perusriippuvuudet komennolla `uv sync --locked --python 3.12`. Maksullisia palveluita tai kielimallia ei tarvita.

**Eristetty koe**. Pysäytä ensin Lab ja erillinen vastaanotin. Aja Labin kansiossa `sh hook.sh test`. Koe käyttää omaa salattua kantaa, luo kaksi häiriötä ja poistaa testiaineiston. Tulokset näkyvät päätteessä. [Mittaukset](TESTAUS.md).

**Tallennus omaan jonoon**. Varmuuskopioi kanta ja käynnistä Assistant tavalliseen tapaan. Käytä samaa paikallista tietokantaa ja avainta vastaanottimen prosessissa.

1. Luo tunnus kerran Labissa komennolla `sh hook.sh init`.
2. Käynnistä Assistantin kansiossa `.venv/bin/python alert_receiver.py --token-file ../enterprise-infrastructure-lab/secrets/receiver.key`. Jätä prosessi käyntiin.
3. Käynnistä Labissa `sh hook.sh up`. Odota tervettä palvelua. Luo hallittu häiriö komennolla `docker compose exec -T api touch /tmp/fault`. Palauta palvelu aina komennolla `docker compose exec -T api rm -f /tmp/fault`.
4. Tarkista HTTP 200 osoitteessa http://127.0.0.1:18100/health ja avaa P1-pyyntö uudelleen. Tarkista aikajana, kirjaa ratkaisu ja vahvista. Lopeta Lab komennolla `sh hook.sh down` ja vastaanotin Ctrl+C:llä. Tavallinen Lab käynnistyy ilman välitystä.

Vastaanotin hyväksyy yhden Alertmanager v4 -hälytyksen kerrallaan. Kohde on kiinteä, joten UTC-muotoinen aloitusaika erottaa häiriöt. SQLCipherin kirjoituslukko kattaa tunnisteen, pyynnön ja tapahtumat. Toisto saa vastauksen 200. Ensin saapuva palautuminen luo avoimen pyynnön palautumismerkinnällä. Uusi aloitusaika tulkitaan uudeksi häiriöksi myös lähettäjän tilan kadotessa. Yli vuorokauden vanha alkava tai päättynyt tapahtuma hylätään. Kellon sallittu etumatka on kaksi minuuttia. Pitkä katkos voi hukata ilmoituksen. Tarkista tällöin tilanne Prometheuksesta ja jonosta käsin.
