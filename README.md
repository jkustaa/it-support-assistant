# IT Support Assistant

Suomeksi ja englanniksi toimiva IT-tuen työnäyte. Käyttäjä voi etsiä ohjeen tai tehdä tukipyynnön suoraan. Tukihenkilö käsittelee pyynnöt ja seuraa ratkaisuaikoja. Ylläpitäjä tarkistaa yhteiseen hakuun päätyvät ohjeet.

**1.3.0** · Python 3.12, Waitress, SQLCipher, Argon2id ja valinnainen paikallinen Ollama. Kokeile kuvitteellisella aineistolla. [Tietoturva](SECURITY.md) · [Linux ja AWS](PALVELIN.md) · [Testitulokset](TESTAUS.md)

## Kokeile IT-tukea käyttäjänä ja tukihenkilönä

[Arkkitehtuuri, tekniset valinnat ja lähteet](ARKKITEHTUURI.md) · [106 kysymyksen arviointi](TESTAUS.md)

**[Esittely suomeksi](https://jkustaa.github.io/it-support-assistant/)** · **[Demo in English](https://jkustaa.github.io/it-support-assistant/?lang=en)** · Ei asennusta, kirjautumista tai mallilatauksia.

1. Valitse **Muut ei kuule mua**. Chat näyttää mikrofoniohjeen KB-003. **Ohje auttoi** tyhjentää keskustelun luomatta pyyntöä.
2. Valitse **Tulostin ei toimi** ja sitten **Ei auttanut**. Korjaa kuvaus ja lisää vaikutus sekä kokeillut vaiheet. Vahvista esimerkkipyyntö.
3. Vaihda näkymään **IT-tuki**. Valitse luomasi pyyntö, vaihda tilaksi **Ratkaistu**, kirjaa ratkaisu ja tallenna. Palaa **Käyttäjä**-näkymään lukemaan vastaus.
4. Kokeile myös suoraa polkua **Tee tukipyyntö**. Kirjoita ongelmaksi ”VPN ei yhdistä”. Selain ehdottaa ohjetta jo kirjoittaessa.

![Esittelyn mikrofoniohje](kuvat/itsepalvelu.png)

<details>
<summary>Näytä IT-tuen työjono</summary>

![Esittelyn työjono](kuvat/tyojono.png)

</details>

## Uutta versiossa 1.3.0

- **Suomi ja English**. Valitse kieli kirjautumissivulla tai esittelyssä. Kokeile englanniksi *Printer is not working*. Käyttöliittymä ja 24 mukana tulevaa ohjetta on käännetty. Käyttäjien tekstit, omat ohjeet ja osa tapahtumista säilyvät alkuperäiskielellä. Esittelyn kielenvaihto aloittaa harjoituksen alusta.
- **Integraatiot**. Avaa työjonosta Jira- tai ServiceNow-esikatselu. [MCP-, REST-, Docker Compose- ja Entra-ohjeet](INTEGRAATIOT.md) · [OpenAPI](openapi.json). Kaikki esimerkit toimivat ilman maksullisia integraatiotunnuksia. Microsoft-kirjautuminen vaatii organisaation omat asetukset.
- **Haun toiminta**. Ylläpito näkee vaiheiden keskimääräisen keston, virheet ja mallikutsut. Tilastoista näkee sanahaun ja mallin hyväksymien ohjeiden palautteet erikseen.
- **Automaattinen vertailu**. [Testitulokset](TESTAUS.md) erottavat koko sovelluksen ja erillisen malliketjun laadun. Kokeile kevyttä hakua ensin.

## Versiossa 1.2.0 lisättyä

Kokeile **Tulostin ei toimi → Näytä haun vaiheet**. Selainharjoitus näyttää paikallisen sanahaun kulun. Sisäisessä palvelussa näet lisäksi, käynnistettiinkö Strands, merkityshaku tai osuman arviointi.

| Paikallinen käynnistys | Mitä tapahtuu |
| --- | --- |
| `./start.sh` | Kevyt oletus. Sanahaku toimii ilman malleja. |
| `SUPPORT_KEYWORD_ONLY=0 ./start.sh` | Paikallinen Ollama auttaa, kun sanahaku ei riitä. |
| `SUPPORT_STRANDS=1 ./start.sh` | Sama mallihaku kahdella peräkkäisellä Strands-vaiheella. |

Pysäytä edellinen prosessi ennen tilan vaihtoa. Kaksi viimeistä vaihtoehtoa tarvitsevat Ollaman sekä mallit `qwen3-embedding:0.6b` ja `qwen2.5:3b`. Ensimmäinen Strands-käynnistys asentaa valinnaiset riippuvuudet. Eksplisiittinen `SUPPORT_KEYWORD_ONLY=1` estää mallikutsut myös Strands-tilassa. AWS-tunnuksia ei tarvita.

[Työnkulun toteutus](routing.py) · [Arkkitehtuuri](ARKKITEHTUURI.md) · [Laatukriteerit ja paikallisen malliketjun testi](TESTAUS.md)

## Versiossa 1.1.0 lisättyä

- **Miksi sain tämän ohjeen?** Vastauksen yhteydessä näkyy, löytyikö ohje sanahaulla vai tarkistiko paikallinen Qwen sen sopivuuden. Julkinen esittely käyttää sanahakua.
- **Haun toiminta** näyttää kirjautuneelle ylläpitäjälle käytössä olevan hakutavan, hakujen keskimääräisen keston, tulosjakauman ja kummankin mallin kutsuyritykset. Luvut alkavat alusta palvelinprosessin käynnistyessä. Näkymä ei käynnistä mallia.
- **Tilastot → Mahdolliset häiriöt** näyttää tuelle saman palvelun avoimia pyyntöjä viimeiseltä puolelta tunnilta. Tarkista ehdotetut pyyntönumerot työjonossa. Yhteinen palvelu ei vielä osoita samaa vikaa.
- **Tilastot → Ohjepalaute** nostaa tarkistettavaksi ohjeet, joista on 90 päivässä vähintään kolme kielteistä arviota ja enemmän kielteisiä kuin myönteisiä arvioita. Sama henkilö voi antaa useita arvioita eri hauista. Sisältö ei muutu automaattisesti.

Pysäytä käynnissä oleva paikallinen palvelu ennen tilan vaihtoa. Käytä kevyttä hakua komennolla `./start.sh` tai kokeile mallihakua komennolla `SUPPORT_KEYWORD_ONLY=0 ./start.sh`. Käynnistä jälkimmäistä varten Ollama ja varmista mallien saatavuus. [Mitatut ajat ja testit](TESTAUS.md).

## Oma asennus 1.3.0

Aja macOS- tai Linux-koneella projektikansiossa `./start.sh`, kun uv on asennettu. Ensimmäinen käynnistys tarvitsee verkkoyhteyden riippuvuuksia varten. Valitse admin-tunnukselle salasana ja avaa http://127.0.0.1:8765. Oletuksena kevyt sanahaku toimii ilman pilveä ja kielimallia. Pikakäynnistys synkronoi paikallisen virtuaaliympäristön ja poistaa ylimääräiset lisäosat. Käytä palvelimella [palvelinohjetta](PALVELIN.md).

- **[Oma dokumentaatio ja ohjeiden jakaminen](OHJEPAKETIT.md)**. Tuonti tekstitiedostosta onnistuu paikallisesti. Allekirjoitettujen pakettien siirrot ovat oletuksena suljettuja. Julkisessa esittelyssä ei ole siirtotoimintoa.
- **Ulkoasu**. Kokeile `SUPPORT_NAME="Kidepolku IT" SUPPORT_THEME=teal ./start.sh`. Teemat ovat blue, teal ja plum. Nimi näkyy jo ennen kirjautumista.
- **Raportointi**. Rajaa tukipyynnöt ja vie enintään 200 uusinta osumaa CSV-tiedostoon tai valitse tulostusikkunassa PDF-tallennus. Käyttäjä saa vain omat pyyntönsä. Säilytä tiedostot suojatussa paikassa.
- **Päivitys versiosta 0.9.0–1.2.0**. Tee ensin `.venv/bin/python manage.py backup` ja varmista avaimen saatavuus. Pysäytä vanha prosessi, päivitä lähdekoodi ja käynnistä samasta kansiosta. Älä alusta olemassa olevaa kantaa uudelleen.

### Versiossa 0.9.0 lisättyä

- Kirjoita **Ääni ei toimi** ja valitse **Mikrofoni** tai **Kuulokkeet**. Myös kuvan, verkon ja kirjautumisen epäselviin aloituksiin voi saada yhden tarkentavan kysymyksen. Lomakkeelle voi siirtyä milloin tahansa.
- Haku tunnistaa tavallisia suomen sijapäätteitä ja rajatusta sanastosta yhden puuttuvan kirjaimen tai kahden vierekkäisen kirjaimen vaihdon. Tunnistus ei muuta alkuperäistä syötettä.
- Uudet ohjeet kattavat Teamsin, Microsoft 365:n aktivoinnin, Windows Updaten, Microsoft Entran, Intunen ja SharePointin. [Microsoftin lähteet](ARKKITEHTUURI.md#microsoft-ohjeiden-lähteet).
- Avaa IT-tuen näkymässä **Häiriötiedotteen hallinta**. Valitse palvelu, vaihe ja kesto (1, 4 tai 8 tuntia). Vahvista julkaisu. **Päätä häiriö** poistaa tiedotteen näkyvistä. Sisäisessä palvelussa avoimet käyttäjänäkymät tarkistavat tilanteen minuutin välein. Esittelyssä tiedot koskevat omaa harjoitusta.

Päivitys versiosta 0.8.0 onnistuu pysäyttämällä palvelu, ottamalla kopio komennolla `.venv/bin/python manage.py backup`, päivittämällä tiedostot ja suorittamalla `uv sync --locked` ja `.venv/bin/python app.py`. Säilytä tarvittavat lisäosat. Käynnistys lisää uudet perusohjeet ja tiedotetaulun automaattisesti. Mallit ja vanhat pyynnöt säilyvät.

### Kokeile palautetta ja häiriöiden tunnistamista

Aloita alusta ja valitse **VPN ei yhdistä**. Anna ohjeelle arvio **Kyllä** tai **Ei**. Valitse **Ei auttanut** ja luo esimerkkipyyntö. Avaa **IT-tuki**. Näet kokeilusi palautteen ja ehdotuksen verrata uutta pyyntöä etäyhteyspyyntöön #1048. Päivittäminen tyhjentää myös arviot.

### Ohjattu harjoitus IT-tuen näkymässä

1. Ota etäyhteyspyyntö #1048 työn alle. Tarkista vaikutus, jo kokeillut vaiheet ja laite LT-014.
2. Valitse **Täytä malliratkaisu**. Vertaa tuen omaa muistiinpanoa käyttäjälle näkyvään ratkaisuun. Muokkaa tekstiä ja tallenna.
3. Tarkista tapahtumat ja ratkaistujen määrä. Avaa **Laitteet** ja katso, mitä muita pyyntöjä samaan laitteeseen liittyy.

Esittelyssä on yhdeksän pyyntöä ja kuusi laitetta kuvitteellisesta yrityksestä. Käytä vain keksittyjä tietoja. Sivun päivitys palauttaa lähtötilanteen. Käyttöliittymä on yhteinen paikallisen hallintapaneelin kanssa. GitHub Pages -versio simuloi tallennuksen selaimessa. Kirjautumista, tietokantaa ja tekoälyhakua voi kokeilla paikallisesti.

## Kevyt käyttö ilman mallikutsuja

Jos koneessa on vähän muistia, käynnistä palvelu seuraavasti. Pysäytä ensin mahdollinen käynnissä oleva palvelu.

```sh
SUPPORT_KEYWORD_ONLY=1 .venv/bin/python app.py
```

Perusohjeet, paikalliset hakusanat ja tukipyynnöt toimivat edelleen. Jos sopivaa ohjetta ei löydy, käyttäjä voi tarkentaa kysymystä tai täyttää pyynnön heti. Suoraan käynnistetty app.py käyttää tarvittaessa paikallista Ollamaa, ellei SUPPORT_KEYWORD_ONLY=1 ole asetettu. Mallit ajetaan peräkkäin.

## Ohjeiden laadun seuranta 0.8.0

| Rooli | Käyttö |
| --- | --- |
| Käyttäjä | Arvioi halutessasi yksittäinen chat-ohje. Arvio on erillinen keskustelun lopettamisesta ja pyynnön tekemisestä. |
| IT-tuki | **Tilastot** näyttää 90 UTC-kalenteripäivän vastausmäärät ja ohjekohtaiset arviot. Esimerkiksi 7 myönteistä arviota kymmenestä kertoo arvioijien kokemuksesta. Se ei kerro montako tukipyyntöä vältettiin. |
| IT-tuki | **Hallintapaneeli** näyttää avoimella pyynnöllä enintään viisi muuta avointa pyyntöä, joiden luontiajat eroavat enintään vuorokauden. Ehdotukseen riittää sama laite, sama kuvaus tai sama perusohje. Vertailu käyttää työjonon kuvauksista enintään 120 merkkiä. Tarkista ehdotus itse. Pyyntöjä ei yhdistetä automaattisesti. |
| Ylläpitäjä | **Ohjepankki → Paikallinen sanasto** liittää yhden yleisen sanan valittuun ohjeeseen. Kokeile sanaa ”printterii” ja tulostusohjetta. Hakusanan voi poistaa. Sanasto vaikuttaa paikalliseen chatiin ja komentorivihakuun. Selaimessa kirjoittaessa näytetään vain julkisen sanaston ehdotuksia. |
| Ylläpitäjä | **Hyväksytyt lisäohjeet** näyttää vanhenemispäivät. Tarkista sisältö ja lähde ennen uusimista. Voimassaolo alkaa päivityspäivästä ja päättyy ilmoitetun päivän alussa UTC-ajassa. Voit myös keskeyttää näkyvyyden heti. |

**Päivitys versiosta 0.7.0.** Pysäytä sovellus, ota kopio komennolla `.venv/bin/python manage.py backup`, päivitä tiedostot ja suorita `uv sync --locked` ja `.venv/bin/python app.py`. Säilytä tarvittavat lisäosat. Ensikäynnistys lisää tilastot, sanaston ja ohjeiden voimassaolon. Aiemmat lisäohjeet saavat 180 päivää ensimmäisestä päivityksestä. Tarkista ne heti, jos ajantasaisuus on epävarma. Uusien lisäohjeiden oletus on 180 päivää. Julkaisuun sisältyvät 24 perusohjetta päivitetään koodin mukana.

Ratkaistujen tukipyyntöjen automaattinen poisto on oletuksena pois päältä. [Säilytysaika ja esikatselu](SECURITY.md#säilytysajat). [Hakulaadun mittaaminen](TESTAUS.md).

## Miten ohje löytyy ja mitä tallentuu?

| Vaihe | Paikallisen sovelluksen toiminta |
| --- | --- |
| Ongelma-kenttään kirjoittaminen | Selain näyttää enintään kaksi sopivaa perusohjetta. Ehdotuksia varten ei lähetetä näppäilyjä palvelimelle. |
| Viestin lähetys | Palvelin saa ensin tekstin peittotarkistukseen. Selain pyytää tarkistamaan muutetun tekstin. Haku saa enintään kahdeksan viimeistä käyttäjäviestiä. Näkyvä keskustelu voi olla pidempi. |
| Ohjehaku | Avainsanat ja tarkistetut puhekieliset muodot haetaan ensin. Jos ne eivät riitä, paikallinen Ollama voi arvioida uusimman peitetyn kysymyksen ja yhden ohjeen yhteensopivuutta. Käyttäjä näkee valmiin ohjeen lähdetunnuksineen. |
| Luonnos | Ensimmäinen viesti ehdotetaan ongelmaksi tyhjään kenttään. **Tarkista luonnos** voi poimia esimerkiksi ilmaukset ”Vaikutus: tiimi” ja ”Kokeilin testisivua”. Tarkista tiedot ennen hyväksymistä. |
| Ratkaisu itse | **Ongelma ratkesi** tyhjentää keskustelun ja luonnoksen vahvistuksen jälkeen. Tukipyyntöä ei synny. |
| Tuen apu | **Tarvitsen tukea** siirtää suoraan lomakkeelle. Vahvistus tallentaa kuvauksen, vaikutuksen ja kokeillut vaiheet sekä pyynnön tunnisteen, omistajan, ajan, tilan ja prioriteetin. Keskustelusta ei tallenneta erillistä kopiota. |
| Seuranta | **Omat pyynnöt** näyttää oman pyynnön tilan ja kirjauksen ratkaisusta. Tukitiimillä on lisäksi sisäiset merkinnät. |

Julkinen esittely käyttää vain selaimen muistia ja 24 kuvitteellista perusohjetta. Roolin vaihto on harjoitus. Yrityksen käyttöliittymä edellyttää kirjautumista ja erillistä käyttöönottoa. Esittelyyn ei kuulu yrityksen ohjeita tai oikeita tukipyyntöjä.

### Ohjeiden kehittäminen

Malli ei kouluttaudu viesteillä. Ylläpitäjä voi yleistää tarkistetun ratkaisun ohjepankkiin. Lisää yleiset sanamuodot ja kirjoitusvirheet vain keksittyinä esimerkkeinä tiedoston `support.py` sanastoihin ja testaa myös väärät osumat. Päivitä julkiset perusohjeet komennolla `.venv/bin/python demo_catalog.py`. Vienti käyttää lähdekoodin vakioita. Älä lisää vakioihin organisaation omia tietoja.

Myös versiosta 0.6.0 voi päivittää yllä kuvatulla tavalla.

## Hallintapaneeli 0.6.0

IT-tuki ja ylläpito voivat jakaa vastuuta, seurata avoimien pyyntöjen tavoiteaikoja ja lisätä laitteita. Avaa **Hallintapaneeli → Laitteet → Lisää laite**. Tunnus on pysyvä. Liitä laite valitsemalla se pyynnöllä ja tallentamalla muutokset. Poistettu laite säilyttää vanhat liitokset. Uusia liitoksia siihen ei sallita. Aikajana näyttää tekijän, ajan (UTC), tilan, prioriteetin, vastuun ja laitelinkityksen muutokset sekä sisäiset merkinnät. Uudelleenavaus poistaa ratkaisun. Tekstikentistä ei ylläpidetä versiohistoriaa.

Päivitys versiosta 0.5.0 onnistuu pysäyttämällä sovellus, ottamalla kopio komennolla `.venv/bin/python manage.py backup`, päivittämällä tiedostot ja ajamalla `uv sync --locked` sekä `.venv/bin/python app.py`. Säilytä käytössä olevat valinnaiset lisäosat. Uudet taulut lisätään käynnistyksessä. Vanhoilla pyynnöillä ei ole takautuvaa historiaa. Näkymä lataa koko työjonon ja laiteluettelon, joten se on tarkoitettu pienelle tiimille. Avaa näkymä uudelleen tietojen virkistämiseksi. Ristiriitatilanteessa kopioi oma luonnos talteen ja avaa pyyntö uudelleen.

## Versiossa 0.5.0 lisätyt ominaisuudet

| Ominaisuus | Paikallisesti | Käyttöönotto |
| --- | --- | --- |
| Kaksivaiheinen kirjautuminen | Kyllä | Käyttäjä liittää tunnistussovelluksen itse |
| Salatut kopiot ja palautustestit | Kyllä | Käynnistyy automaattisesti, seitsemän viimeistä automaattikopiota säilytetään |
| Tapahtumaloki | Kyllä | Ylläpitäjän Tapahtumat-näkymä |
| Docker Compose | Kyllä | Vaihtoehto natiiville Python-asennukselle |
| Microsoft Entra ID | Valinnainen verkkopalvelu | Erillinen lisäosa ja organisaation asetukset |
| AWS KMS | Valinnainen verkkopalvelu | Erillinen lisäosa ja AWS-käyttöoikeudet |

**Perusasennus ei vaadi AWS-tiliä eikä käynnistä pilvipalveluja.** 8 Gt:n Intel-Macilla suositus on suora Python-käynnistys. Mallit ajetaan edelleen peräkkäin. [Päivitys versiosta 0.4.0, tunnistussovellus, varmistukset ja Docker](KAYTTO-05.md) · [Entra ja KMS](PALVELIN.md#5-valinnaiset-integraatiot)

## Käynnistys Macilla tai Linuxilla

Asenna uv ja käytä yksityistä projektihakemistoa. Ensimmäinen asennus tarvitsee verkkoyhteyden pakettien hakemiseen. Käytä lukittuja riippuvuuksia. Aiempi --no-project-käynnistys ei enää riitä.

```sh
uv sync --locked --python 3.12 --no-build
.venv/bin/python manage.py init
.venv/bin/python app.py
```

**Valitse vain yksi alustustapa.** Uudelle kannalle init kysyy admin-tunnuksen salasanan. Jos päivität salaamatonta versiota 0.3.0, pysäytä sovellus ja komentorivityökalu, ota suojattu varmuuskopio ja käytä init-komennon tilalla `.venv/bin/python manage.py migrate`. Muunnos tarkistaa eheyttä ja vertaa vanhoja rivejä ennen tiedoston vaihtamista. Aiemmat pyynnöt ovat omistajattomia ja näkyvät vain tuelle ja ylläpitäjälle. Jos kanta on jo salattu ja alustettu, käynnistä pelkkä app.py.

Avaa [paikallinen työtila](http://127.0.0.1:8765/). Käyttäjätunnus on `admin`. Jos alustus tehtiin valinnaisella `--bootstrap`-asetuksella, ensisalasana on tiedostossa `.private/initial.secret` oletuspolkuja käytettäessä. Macilla voit kopioida sen komennolla `pbcopy < .private/initial.secret`. Vaihda salasana, kirjaudu uudelleen, tyhjennä leikepöytä ja poista käytöstä poistunut ensisalasanatiedosto. **Säilytä tietokannan avain .private/database.key**. Se ei ole salasana.

## Kuka saa tehdä mitä?

| Toiminto | Käyttäjä | IT-tuki | Ylläpitäjä |
| --- | --- | --- | --- |
| Keskustelu, luonnos ja pyynnön luonti | Kyllä | Kyllä | Kyllä |
| Pyyntöjen haku ja lukeminen | Vain omat | Kaikki | Kaikki |
| Muokkaus, tilat, priorisointi ja tilastot | Ei | Kyllä | Kyllä |
| Ohjeiden hyväksyntä, poisto ja valinnainen verkkohaku | Ei | Ei | Kyllä |

Tavallinen pyyntö alkaa tilasta Uusi ja prioriteetista P3. Hakutulosten määrät on rajattu samaan joukkoon kuin näkyvät pyynnöt. Kaikki käyttäjät voivat saada hyväksyttyjä ohjeita chatbotissa. Selaimen ylläpitäjärooli ei anna komentotulkin tai palvelimen hallintaoikeutta.

### Käyttäjien hallinta palvelimen päätteessä

```sh
.venv/bin/python manage.py create testi requester
.venv/bin/python manage.py create tukija support
.venv/bin/python manage.py list
.venv/bin/python manage.py reset testi
.venv/bin/python manage.py disable testi
.venv/bin/python manage.py enable testi
.venv/bin/python manage.py events
```

Komennot ovat erillisiä esimerkkejä. Roolit ovat requester, support ja admin. Tunnus on 3–48 merkkiä, pieniä englannin kirjaimia, numeroita, pisteitä, alaviivoja tai yhdysmerkkejä. Uuden tunnuksen ja salasanan palautuksen jälkeen salasana on vaihdettava selaimessa. Käytä vähintään 15 merkkiä. Älä anna salasanoja komentoriviargumentteina. Käyttäjän sulkeminen katkaisee oikeudet seuraavassa pyynnössä. Listaus näyttää tunnuksen, roolin, aktiivisuuden, paikallisen MFA:n ja Entra-kytkennän.

## Viisi rajattua tehtävätoimintoa

**Kokeile ilman verkkoyhteyttä.** Käynnistä työtila yllä olevilla ohjeilla, kirjoita ongelmaksi ”VPN ei toimi” ja vaikutukseksi ”Koko toimipiste”. Valitse **Tarkista ja ehdota prioriteettia**. Saat yhteenvedon, luokan ja perustellun P1-ehdotuksen. Voit sulkea ehdotuksen tai käyttää sitä lomakkeella. Päätä itse, vastaako kiireellisyys tilannetta.

| Tehtävä | Toteutus ja rajaus |
| --- | --- |
| Tietojen suojaus | [privacy.py](privacy.py) peittää tunnistettuja merkkijonoja ennen mallikutsua ja tallennusta. Tarkista tulos itse. |
| Luokittelu | [agents.py](agents.py) päättelee aiheen ja ehdottaa prioriteettia tekstin perusteella. Aihe on ehdotus, jota ei tallenneta erikseen. |
| Dokumentointi | Yhteenveto perustuu lomakkeeseen. Uuden pyynnön tyhjiin kenttiin voidaan ehdottaa keskustelun ilmauksia kuten ”Vaikutus: tiimi” ja ”Kokeilin uudelleenkäynnistystä”. |
| Ratkaisuhaku | [app.py](app.py) etsii ensin paikallisen osuman. Tarvittaessa Ollama arvioi yhden vektorihaun ehdokkaan. |
| Lähteiden haku | [importer.py](importer.py) hakee vain käyttäjän erikseen valitseman valmistajan artikkelin. [library.py](library.py) hallitsee hyväksyntää. |

Nämä tehtäväagentit ovat rajattuja ohjelmatoimintoja. Vain semanttinen haku käyttää malleja. Tehtävät eivät käynnistä toisiaan itsenäisesti. **Tilastot** näyttää koko rekisterin tilat, prioriteetit, myöhässä olevat avoimet pyynnöt sekä ratkaistujen pyyntöjen keskimääräisen ajan ja tavoiteosuman. Viiva tarkoittaa, ettei ratkaisuja ole.

### Ratkaisusta uusi ohje ylläpitäjänä

1. Avaa **Tukipyynnöt → Ratkaisuarkisto** ja valitse tallennettu ratkaisu.
2. Valitse **Tee ratkaisusta ohje**. Tarkista ongelmasta ja ratkaisusta esitäytetyt tekstit. Pitkät tekstit katkaistaan 100 ja 600 merkkiin.
3. Yleistä ohje, poista tunnisteet ja lisää hakusanat välilyönnein. Vahvista vasta tarkistuksen jälkeen.
4. Aloita uusi keskustelu ja kokeile hakusanaa. Lähteenä näkyy OH-tunniste. **Ohjepankki** näyttää hyväksytyt lisäohjeet ja mahdollistaa poistamisen.

Ohje on itsenäinen kopio. Alkuperäisen tukipyynnön muokkaaminen tai avaaminen uudelleen ei muuta ohjetta. Alkuperäistä pyyntöä ei käytetä hakudokumenttina.

### Valinnainen verkkohaku

Tavallinen käynnistys pitää verkkohaun pois päältä. Jos käyttö on sallittua, pysäytä ensin vanha palvelin ja käynnistä macOS- tai Linux-päätteessä:

```sh
SUPPORT_WEB=1 .venv/bin/python app.py
```

Valitse ylläpitäjänä **Ohjepankki** ja hae [Macin Wi-Fi-ohje](https://support.apple.com/fi-fi/101588) tai [kameraohje](https://support.apple.com/fi-fi/102437). Selain näyttää otteen. Tarkista lähde ja kirjoita lyhyt oma ohje 10 minuutin kuluessa. Esikatselun voi sulkea tallentamatta. Verkkohaku ei käynnisty keskustelusta. Jos organisaation verkkosäännöt estävät haun, käytä paikallista ohjepankkia.

## Tukipyynnön käsittely tukihenkilönä

**Siirry suoraan tukipyyntöön** vie lomakkeelle ilman keskustelua. Sama ohjekortti näytetään vain kerran keskustelussa. Toistuva kysymys, ”Ei auttanut” tai kaksi peräkkäistä tuloksetonta hakua päättää ohjehaun. Uusi keskustelu aloittaa alusta.

1. Kirjaa oire, vaikutus ja kokeillut vaiheet. Jos mitään ei ole kokeiltu, kirjoita ”Ei vielä kokeiluja”.
2. Valitse prioriteetti vaikutuksen ja kiireellisyyden mukaan. Vahvista tallennus.
3. Avaa **Tukipyynnöt**. Voit rajata listaa tilan tai prioriteetin mukaan ja hakea ongelman tai ratkaisun tekstistä. Paina **Hae**. Avaa pyyntö ja vaihda tila esimerkiksi **Työn alla** tai **Odottaa**.
4. Valitse **Ratkaistu** ja kirjaa toimiva ratkaisu. **Ratkaisuarkisto** näyttää ratkaistut pyynnöt. Ratkaisun tekstin korjaus säilyttää alkuperäisen ratkaisuajan. Uudelleenavaaminen poistaa ratkaisun ja sen ajan vahvistuksen jälkeen. Säilytä tarvittavat havainnot kokeiltujen vaiheiden kentässä ennen avaamista.

| Prioriteetti | Esimerkki | Ratkaisuaika |
| --- | --- | ---: |
| P1 Kriittinen | Koko toimipisteen työ pysähtyy | 4 h |
| P2 Korkea | Tiimin keskeinen toiminto estyy | 12 h |
| P3 Normaali | Yhden käyttäjän ongelma, kiertotie käytössä | 48 h |
| P4 Matala | Kiireetön neuvontapyyntö | 120 h |

Nämä ovat esimerkkitavoitteita. [workflow.py](workflow.py) laskee määräajan luontihetkestä kalenteritunteina myös odotuksen ja viikonlopun aikana. Luettelossa määräajat ovat UTC-ajassa. Prioriteetin muutos laskee tavoitteen uudelleen alkuperäisestä luontiajasta myös ratkaistuille pyynnöille. Aikarajalla valmistunut ratkaisu on ajoissa. Yhteenveto kattaa koko rekisterin rajauksesta riippumatta. Valitse **Päivitä** tarkistaaksesi tilanteen. Seuranta koskee ratkaisuaikaa. Ensivastetta, työaikakalenteria tai taustahälytyksiä ei ole.

Vanhoille pyynnöille asetetaan Uusi ja P3. Niiden alkuperäinen luontiaika säilyy, joten ne voivat näkyä myöhästyneinä heti päivityksen jälkeen.

### Esimerkkitapaus

| Vaihe | Esimerkki |
| --- | --- |
| Oire | Kirjoita ”Kokouksessa muut eivät kuule minua”. |
| Rajaus | KB-003 neuvoo tarkistamaan mykistyksen ja mikrofonivalinnan sekä kokeilemaan testipuhelua. |
| Jatko | Kirjoita ”Ei auttanut”. Avustaja ehdottaa asian siirtämistä tuelle. |
| Vaikutus | Kirjaa ”Yksi etäosallistuja ei pysty esittelemään kokouksessa”. |
| Kokeilut | Kirjaa vain toteutuneet vaiheet, esimerkiksi ”Mykistys pois, oikea mikrofoni valittu, testipuhelu edelleen äänetön”. |
| Seuranta | Vahvista tallennus. Avaa **Tukipyynnöt**, valitse numero, täydennä havaintoja ja vahvista muutos. |

Pyyntö jää paikalliseen rekisteriin. Sovellus ei lähetä sitä tukijärjestelmään. Näet 20 uusinta pyyntöä kerrallaan. Jos toinen välilehti ehti muokata pyyntöä, säilytä omat muutoksesi ja päivitä luettelo. Lukitseminen, sivun päivitys tai 15 minuutin käyttämättömyys voi hävittää luonnoksen.

## Miksi pieni malli riittää tähän tehtävään?

Ensimmäisessä kokeilussa kielimalli toisti osan omasta ohjeestaan käyttäjälle. Tässä versiossa malli arvioi ehdotetun lähteen sopivuutta. Käyttäjä näkee suomenkielisen alkuperäisohjeen tunnisteineen. Näin tekniset neuvot voi tarkistaa ja korjata yhdessä paikassa.

```mermaid
flowchart TD
    A[Selain] --> B[Python-palvelin]
    B --> C{Avainsana tai tuttu ilmaus?}
    C -->|Kyllä| D[Ohjekortti]
    C -->|Ei| E[Paikallinen vektorihaku]
    E -->|Selvä ehdokas| F{Qwen hyväksyy?}
    F -->|Kyllä| D
    F -->|Ei| G[Pyydä lisätietoa]
    E -->|Heikko osuma| G
    B -->|Vahvistettu tallennus| H[(SQLite)]
```

- **Nopea haku.** 24 ohjetta kattavat muun muassa laitteita, VPN:n, verkkoyhteydet, sähköpostin ja tietojenkalastelun. Tunnistetut ilmaukset toimivat ilman Ollamaa. Viimeisiä viestejä käytetään toiston tunnistamiseen.
- **Semanttinen haku.** Käynnistä halutessasi paikallinen Ollama osoitteessa 127.0.0.1 portissa 11434. Tarkista komennolla `ollama list`, että mallit `qwen3-embedding:0.6b` ja `qwen2.5:3b` ovat asennettuina. Sovellus ei lataa malleja verkosta.
- **Muistinkäyttö.** Ohjevektorit jäävät prosessin muistiin. Mallikutsut ajetaan peräkkäin. Vektorointi käsittelee enintään 18 uutta ohjetta erässä. Välierän jälkeen malli pidetään valmiina enintään 15 sekuntia. Viimeisen erän ja luokittelun jälkeen pyydetään muistin vapautusta. Ensihaku voi kestää kymmeniä sekunteja. Avainsanahaku ja lomake toimivat myös mallin ollessa varattu.
- **Tietovirta.** Mallille välitetään tarvittaessa nykyinen kysymys ja ohjeaineisto. Tallennettuja pyyntöjä ei käytetä hakuaineistona. Keskustelua ei tallenneta tietokantaan. Ensimmäinen viesti kopioidaan muokattavaksi ongelmakuvaukseksi.

## Ylläpito ja testaaminen

```sh
.venv/bin/python -m unittest -v
.venv/bin/python evaluate.py
.venv/bin/python support.py
```

Ensimmäinen komento ajaa automaattitestit ilman malleja. Toinen käyttää oikeaa paikallista Ollamaa ja muistitietokantaa. Kolmas avaa alkuperäisen komentorivityökalun. [Testitulokset ja rajoitteet](TESTAUS.md).

Salattu tietokanta `support.db` luodaan oletuksena projektikansioon. Kopioi se talteen palvelimen ja komentorivityökalun ollessa pysäytettyinä ennen päivitystä. Käynnistys lisää aiempiin tukipyyntöihin versionumeron. Kolme alkuperäistä ohjetta ovat tiedostossa [support.py](support.py). Lisää uudet ohjeet [knowledge.py](knowledge.py)-listan loppuun, jotta tunnisteet säilyvät. Alustus lisää vain puuttuvat tunnisteet. Olemassa olevien ohjeiden päivitys edellyttää erillistä tietokantamuutosta.

Kehityksessä on käytetty Codexia koodin, testien ja dokumentaation laatimiseen.
