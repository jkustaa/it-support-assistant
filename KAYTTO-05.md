# Version 0.5.0 käyttö

## Paikallinen päivitys versiosta 0.4.0

1. Pysäytä vanha palvelin. Säilytä suojattu varmuuskopio tietokannasta ja varmista erikseen, että sen avain on tallessa. Pidä käytössä samat tietokanta- ja avainpolut kuin ennenkin.
2. Asenna lukitut riippuvuudet. Vain paikalliset ominaisuudet asentuvat oletuksena.
3. Tee vielä palautustestattu kopio ennen ensimmäistä käynnistystä. Käynnistys lisää olemassa olevaan salattuun kantaan tunnistautumiskentät. Älä aja init- tai migrate-komentoa 0.4.0-kantaan.

```sh
uv sync --locked --python 3.12 --no-build
.venv/bin/python manage.py backup
.venv/bin/python app.py
```

Asennuksen jälkeen palvelin toimii ilman internetiä. Uusi asennus aloitetaan [README-ohjeesta](README.md). AWS-tiliä, Dockeria, Entraa tai erillistä mallipalvelua ei tarvita perustoimintoihin.

## Kaksivaiheinen kirjautuminen

1. Kirjaudu selaimessa paikallisella käyttäjätunnuksella ja vaihda mahdollinen ensisalasana. Jätä tunnistuskoodi tyhjäksi, kunnes olet ottanut sen käyttöön.
2. Tallenna luonnoksesi ja valitse **Kaksivaiheinen kirjautuminen**. Anna nykyinen salasanasi.
3. Lisää tunnistussovellukseen uusi aikaperusteinen tunnus manuaalisella avaimella. Käytä kuusinumeroista koodia, 30 sekunnin jaksoa ja SHA-1-asetusta. Älä lähetä avainta tai koodia viestillä.
4. Vahvista koodi viidessä minuutissa. Vahvistuksen jälkeen kirjaudu uudelleen seuraavalla koodilla. Käytettyä koodijaksoa ei hyväksytä uudelleen. Epäonnistuneen käyttöönoton jälkeen aloita uudella avaimella.

Toiminto on henkilökohtainen ja vapaaehtoinen. Pidä laitteiden kellot ajassa. Kadonneen laitteen tapauksessa palvelimen ylläpitäjä tarkistaa henkilöllisyyden erillistä kanavaa pitkin ja käyttää komentoa `.venv/bin/python manage.py reset-mfa tunnus`. Se poistaa toisen tekijän ja mitätöi aiemman istunnon. Ota uusi tunnistussovellus käyttöön heti. Salasanan nollaus yksin ei poista toista tekijää. Entra-tunnusten MFA määritellään Microsoftin puolella.

## Automaattinen varmistus ja palautus

Palvelin tarkistaa käynnistyksessä ja tunnin välein, onko uusimmasta automaattikopiosta vähintään 24 tuntia. Jos kopio puuttuu, se tehdään heti. Sammutettuna sovellus ei tee varmistuksia. Oletushakemisto on tietokannan vieressä oleva `.backups`. Vaihtoehtoinen polku asetetaan muuttujalla SUPPORT_BACKUPS. Käytä omaa yksityistä hakemistoa (0700) paikallisella tiedostojärjestelmällä, joka tukee kovia linkkejä.

Kopio tehdään SQLCipherin salatuista tiedostosivuista. Kirjoittajat odottavat tiedostokopioinnin ajan. Vain SQLite DELETE-journalointitapaa tuetaan. Sovellus palauttaa kopion väliaikaiseen testitiedostoon, tarkistaa salauksen eheyden sekä SQLite-rakenteen ja avaa viisi taulua. Vasta tarkistettu kopio julkaistaan. Varaa tilaa kahdelle tilapäiselle tietokantakopiolle. Viimeiset seitsemän automaattikopiota säilytetään. Käsin tehdyt kopiot säilyvät, kunnes ylläpitäjä poistaa ne.

```sh
.venv/bin/python manage.py backup
.venv/bin/python manage.py check .backups/manual-YYYYMMDDTHHMMSSZ.db
.venv/bin/python manage.py restore .backups/manual-YYYYMMDDTHHMMSSZ.db palautettu.db
```

Vaihda esimerkkiin ensimmäisen komennon tulostama tiedostonimi. Palautus edellyttää samaa tietokanta-avainta ja uutta kohdepolkua. Se ei korvaa ajossa olevaa kantaa. Ota palautettu tiedosto käyttöön vasta erillisessä koeympäristössä, tarkista käyttäjät ja roolit ja vaihda pysäytetyn palvelun SUPPORT_DB-polku vasta hyväksytyn tarkistuksen jälkeen. Palautus voi palauttaa myös vanhoja salasanoja, MFA-avaimia ja käyttöoikeuksia. Käsittele ne erikseen.

**Sama levy ei suojaa levyvauriolta.** Siirrä varmennetut kopiot hallitusti toiselle suojatulle tallennusvälineelle. Säilytä avaimen varmistus erillään kopioista. Varmistuksia ei lähetetä pilveen.

## Tapahtumaloki

Ylläpitäjä näkee 100 uusinta tapahtumaa kohdasta **Tapahtumat** tai komennolla `.venv/bin/python manage.py events`. Tapahtumat ovat UTC-ajassa. Tarkista erityisesti varmistusten tulokset. Tyhjä tunniste on merkitty viivalla. Käyttäjälistan kolme viimeistä arvoa ilmoittavat tilin aktiivisuuden, paikallisen MFA:n ja Entra-kytkennän (1 tarkoittaa kyllä).

## Docker-vaihtoehto

Pysäytä ensin samalla portilla toimiva natiivipalvelin. Asenna Docker Compose. Ensirakennus tarvitsee yhteyden kuvarekisteriin ja pakettivarastoon. Kuvassa on paikallinen sovellus ilman pilvilisäosia.

```sh
docker compose build
docker compose run --rm desk python manage.py init
docker compose up -d
docker compose ps
docker compose exec desk python manage.py backup
docker compose down
```

Aja init vain ensimmäisellä asennuskerralla. Tarkista sovellus ennen alasajoa osoitteessa http://127.0.0.1:8765/. Kontti käyttää omia nimettyjä taltioita tietokannalle, avaimelle ja varmistuksille. Natiiviasennuksen käyttäjät eivät siirry konttiin itsestään. Älä poista taltioita tai käytä alasajon volumes-valintaa, jos haluat säilyttää tiedot.

Sovellus ajetaan tavallisena käyttäjänä, juuritiedostojärjestelmä vain luettavana, yksi CPU ja 512 Mt muistia. Rajat koskevat sovelluskonttia. Docker Desktopin virtuaalikone ja Ollama käyttävät muistia erikseen. 8 Gt:n Macilla suositus on natiiviasennus.

Kontin sisällä sovellus kuuntelee kaikkia liitäntöjä. Compose julkaisee portin vain isäntäkoneen 127.0.0.1-osoitteeseen. Älä aseta SUPPORT_CONTAINER-muuttujaa natiivikäytössä tai jaa kontin verkkoa epäluotettavien palveluiden kanssa. Ollama ei sisälly kuvaan. Docker Desktopissa `SUPPORT_KEYWORD_ONLY=0 SUPPORT_DOCKER_OLLAMA=1 docker compose up -d` valitsee osoitteen host.docker.internal. Käytä vain, jos paikallinen Ollama on saavutettavissa turvallisesti. Älä avaa porttia 11434 lähiverkkoon. Yhteyttä isäntäkoneen malliin ei varmennettu kontista.
