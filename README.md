# IT Support Assistant 1.4.0

**[Kokeile suomeksi](https://jkustaa.github.io/it-support-assistant/)** · **[Demo in English](https://jkustaa.github.io/it-support-assistant/?lang=en)** · [Testitulokset](TESTAUS.md) · [Käyttöönotto](KAYTTO-14.md)

Käyttäjä voi etsiä ohjeen tai tehdä tukipyynnön suoraan. Jos ohje ei auta, ensimmäinen viesti siirtyy muokattavaksi luonnokseksi. Käyttäjä tarkistaa, mitä IT-tuelle tallennetaan. Tukihenkilö näkee työjonossa jo kokeillut vaiheet, vaikutuksen ja jäljellä olevan ratkaisuajan.

## Kokeile kahdessa minuutissa

1. Valitse **Muut ei kuule mua**. Avaa **Näytä haun vaiheet** ja tarkista mikrofoniohje KB-003.
2. Valitse **Ei auttanut**. Kirjaa vaikutus ja kokeillut vaiheet. Vahvista esimerkkipyyntö.
3. Vaihda näkymään **IT-tuki**. Avaa pyyntö, vaihda tilaksi **Ratkaistu**, kirjaa ratkaisu ja tallenna. Palaa käyttäjänä lukemaan vastaus.

Esittely toimii selaimessa kuvitteellisilla tiedoilla. Kokeilun muutokset häviävät sivun päivityksessä. Esittely ei käytä kirjautumista, tietokantaa tai kielimallia.

![Käyttäjän näkymä ja mikrofoniohje](kuvat/itsepalvelu.png)

<details>
<summary>Näytä IT-tuen työjono</summary>

![Tukihenkilön näkymä](kuvat/tyojono.png)

</details>

## Miten paikallinen palvelu toimii?

```mermaid
flowchart TD
    U[Selain] --> A[Python-palvelin ja käyttöoikeudet]
    A --> S[Sanahaku hyväksytyistä ohjeista]
    S -->|Osuma| R[Ohje ja lähdetunnus]
    S -->|Epäselvä kysymys| T[Tarkennus tai muokattava luonnos]
    S -->|Ei osumaa ja mallit käytössä| H[Paikallinen hybridihaku]
    H -->|Selvä ehdokas| Q{Qwen hyväksyy?}
    H -->|Epäselvä| T
    Q -->|Kyllä| R
    Q -->|Ei| T
    R -->|Ei auttanut| T
    U -->|Suoraan lomakkeelle| T
    T -->|Käyttäjä vahvistaa| D[(Salattu SQLCipher-kanta)]
```

**Miksi sanahaku on oletus?** Se toimii ilman pilvipalvelua myös 8 Gt:n Intel-Macilla. Suomenkielisessä testisarjassa 105/106 tulosta vastasi odotusta. Erillisessä neljän kysymyksen vertailussa sanahaku sai 4/4 ja mallireitti ilman ensimmäistä sanahakua 1/4. [Mittaukset ja rajoitukset](TESTAUS.md) kuvaavat myös puuttuvat osumat.

## Paikallinen kokeilu

Asenna uv ja aja macOS- tai Linux-koneella projektikansiossa `./start.sh`. Valitse ensimmäisellä kerralla admin-tunnukselle salasana. Avaa [suomeksi](http://127.0.0.1:8765/) tai [englanniksi](http://127.0.0.1:8765/?lang=en). Ensiasennus tarvitsee verkkoyhteyden riippuvuuksia varten. Mallit ja integraatiot ovat valinnaisia.

| Kiinnostuksen kohde | Lisätietoja |
| --- | --- |
| Tukityö, käyttöoikeudet ja palvelutasot | [Käyttäjän opas](KAYTTO.md) |
| Python, Ollama, Strands ja hakutekniikka | [Arkkitehtuuri](ARKKITEHTUURI.md) · [Tekniset päätökset](ADR.md) |
| Allekirjoitetut ohjeet ja tietosuoja | [Omat ohjeet](OHJEPAKETIT.md) · [Tietoturva](SECURITY.md) |
| MCP, REST, Entra ID sekä Jira- ja ServiceNow-simulaatiot | [Integraatiot](INTEGRAATIOT.md) · [OpenAPI](openapi.json) |
| Docker Compose, palvelin ja varmuuskopiot | [Asennus ja päivitys](KAYTTO-14.md) · [Palvelinympäristö](PALVELIN.md) |

Työnäyte on tarkoitettu arviointiin synteettisellä aineistolla. Ulkopuolista tietoturva-auditointia ei ole tehty. Projektille ei ole valittu avointa lähdekoodilisenssiä.
