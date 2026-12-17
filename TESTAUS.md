# Testaus 17.12.2026

## Versio 1.6.0 · paikallinen Alertmanager

[Toisto-ohje](INTEGRAATIOT.md#alertmanager). Docker Desktop, oikea API:n HTTP 503 -vikatila, Prometheus, Alertmanager ja erillinen SQLCipher-kanta. Viimeisen kahden kierroksen kokeen havainnot sekunteina.

| Väli | Normaali | Vastaanotin aluksi pysäytetty |
| --- | ---: | ---: |
| Havaittu 503 → firing | 7,07 | 6,53 |
| firing → pyyntö kannassa | 1,03 | 1,69 |
| Vikakomento → pyyntö kannassa | 8,57 | 8,64 |
| Palautuskomento → HTTP 200 ja terve mittari | 2,03 | 1,97 |
| Palautuskomento → palautumismerkintä | 5,10 | 5,03 |

Tarkistusväli noin 250 ms sekä kyselyajat. Eri lähtöhetkien vuoksi rivit eivät summaudu. Kumpikin häiriö synnytti yhden avoimen P1-pyynnön. Molemmissa havaittiin toisto. Toisessa havaittiin toimitusvirhe ennen käynnistystä. Puuttuva ja väärä tunnus palauttivat 401, rikkinäinen JSON oikealla tunnuksella 400. Näistä ei syntynyt pyyntöjä. Tulokset kuvaavat kahta havaintoa, eivät palvelutasolupausta.

Paikallisesti 105 Python-testiä, joista 100 läpäisi ja 5 ohitettiin. Kaikki 6 Node-testiä ja 19 selaintestiä läpäisivät tarkistukset. Uusi test_alert_receiver kattaa myös neljä samanaikaista toimitusta, simuloidun tietokantavirheen (503), tapahtumien vaihtuneen järjestyksen, käyttäjärajauksen ja vahvistuksen.

## Versio 1.5.0 · 17.12.2026

[Hakuvertailu](https://jkustaa.github.io/it-support-assistant/vertailu.html) näyttää kummankin ajon kaikki kysymykset ja vastausajat. [40 tapausta](checks/holdout.tsv) ja odotukset lukittiin SHA-256-tiivisteellä ennen ensimmäistä ajoa. Ne laadittiin käsin tunnettujen ohjeiden perusteella. Aineistossa ei ole samoja kysymyksiä kuin aiemmissa 106 ja 32 tapauksen sarjoissa. Ulkopuolista arvioijaa ei käytetty.

| Hakutapa | Ensin oikein | Uusinta | Väärä ohje ennen → jälkeen | Turha ohjaus ennen → jälkeen | Uusinnan mediaani |
| --- | --- | --- | --- | --- | --- |
| Sanahaku | 34/40 | 37/40 | 2 → 0 | 4 → 3 | 0,21 ms |
| Vektorihaku | 20/40 | 20/40 | 0 → 0 | 20 → 20 | 1 911 ms |
| Yhdistelmähaku | 34/40 | 37/40 | 2 → 0 | 4 → 3 | 0,31 ms |

Joka menetelmällä neljä oikeaa tarkennusta, kahdeksan aiheellista ohjeesta pidättäytymistä ja nolla teknistä virhettä kummassakin ajossa. Loput 28 edellyttivät oikeaa ensimmäistä ohjetta. Uusinnassa sana- ja yhdistelmähaku löysivät 25/28, vektorihaku 8/28. Turha ohjaus tarkoittaa puuttuvaa ensiosumaa, vaikka ohje löytyisi tietopankista. Mittaus ei havainnoi todellisia siirtoja, käyttäjän vahvistusta tai ongelman ratkeamista.

Ensimmäinen ajo paljasti Teamsin ja SharePointin virheelliset etusijat. Korjattiin oireiden ja nimetyn palvelun käsittelyä sekä kalasteluviestin tunnistusta. Uusinta on regressiotesti. Kuulokkeiden kirjoitusvirhe, salasanan kelpaamattomuus ja verkkokansion taivutus jäivät ilman osumaa. Vanhoissa sarjoissa tulos säilyi 105/106 ja 30/32 ilman vääriä ensiohjeita.

Suoritusjärjestys oli sanahaku, vektorihaku ja yhdistelmähaku samalla Intel-Macilla. Yksi suoritus per kysymys ja menetelmä kummassakin ajossa. Vektorihaku käyttää yhteistä tarkennusta ja qwen3-embedding:0.6b-mallia ilman sanapainoja. Kosiniraja on 0,50 ja ero seuraavaan vähintään 0,10. Yhdistelmähaku on sovelluksen normaali sanahaku ja sen jälkeen tarvittaessa painotettu vektorihaku sekä ehdollinen qwen2.5:3b-tarkistus. Indeksin esilaskenta ei sisälly aikoihin. Uusinnassa yhdistelmähaun kokonaisaika oli noin 20,8 sekuntia ja sanahaun noin 0,009 sekuntia. Mediaani peittää hitaat mallikyselyt.

Aja `.venv/bin/python compare.py` tarkistaaksesi tallennetut tulokset ja nykyisen sanahaun. Komento `.venv/bin/python compare.py --live` ajaa menetelmät paikallisella Ollamalla. Valitsin `--write` yhdessä `--live`-valitsimen kanssa korvaa uusinnan tiedoston. Säilytä ensimmäinen ajo muuttumattomana. CI tarkistaa molemmat tallenteet ja sanahaun ilman mallipalvelua.

Selaintestit kattavat vianmäärityksen molemmissa käyttöliittymissä, luonnoksen sisällön, kysymysrajan, vertailun suodattimet sekä automaattisen saavutettavuustarkistuksen 320 ja 1280 pikselin leveyksillä. Paikallinen kevyt asennus ohitti viisi lisäosatestiä. Käyttöoikeuksien ja SLA-määräaikojen aiemmat regressiotestit kuuluvat testisarjaan.

## Versio 1.4.0

99 Python-testiä Linux-kontissa kaikilla lisäosilla, 5 Node-testiä ja 16 Chrome-testiä läpäistiin. Entran tunnukset olivat paikallisesti allekirjoitettuja testitunnuksia. Ed25519-yhteensopivuus tarkistettiin PyNaClin ja cryptography 50.0.2:n välillä molempiin suuntiin. Docker Desktopin kautta tehty Ollama-kutsu palautti 1 024 ulottuvuuden vektorin.

| Sanahaku | Ennen | Nyt | Väärä ensimmäinen ohje nyt |
| --- | --- | --- | --- |
| Kehityssarja | 96/106 | 105/106 | 0 |
| Lisäsarja | 22/32 | 30/32 | 0 |
| Siirtotesti | 4/4 | 4/4 | 0 |

Sarjat ovat synteettisiä. Myös lisäsarjan lähtötulokset tunnettiin virityksen aikana. Oikeaksi lasketaan myös perusteltu ohjeesta pidättäytyminen. Tunnistamatta jäivät tunnelin muodostaminen kotitoimistolta, työkoneen jähmettyminen ja yhteys verkkolevyyn.

Intel-Macin 1 060 muistissa tehdyn haun mediaani muuttui 0,273 millisekunnista 0,178 millisekuntiin ja p95 arvosta 0,656 arvoon 0,227 ms. Mittaus ei sisällä selainta, palvelinyhteyttä tai mallia. Rajat ovat vähintään 105/106 ja 30/32, nolla väärää ohjetta sekä p95 alle 10 ms.

**Pelkkä malliketju sai 1/4.** Sanahaku ja tarkennukset ohitettiin. Ainoa onnistuminen oli aiheeseen kuulumattoman kysymyksen torjunta. Kolme heikkoa osumaa ja yksi hylkäys, ei palveluvirheitä. Suorassa Ollama-ajossa 24 ohjeen esilaskenta vei 34,28 s, neljä kyselyvektorikutsua yhteensä 12,33 s ja yksi tarkistus 20,09 s. Mallit olivat qwen3-embedding:0.6b ja qwen2.5:3b. Mallitesti jää tavoitteen alle.

axe-core tarkisti viisi näkymää leveyksillä 320 ja 1280 px. Automaattisissa WCAG A- ja AA-tarkistuksissa ei havaittu rikkomuksia. Tarkistimme myös vaakavierityksen ja näppäimistön ohituslinkin. Ruudunlukijatestaus ja ulkopuolinen auditointi puuttuvat.

### Toistaminen

Käytä Linuxissa ensimmäisellä ja selaintestirivillä valitsinta --all-extras valitsimen --extra sharing tilalla. Kevyt asennus ohittaa osan testeistä. Selaintesti edellyttää Chromea.

```sh
uv sync --locked --no-build --extra sharing
npm ci --prefix checks --ignore-scripts
.venv/bin/python -m unittest
node --test test_demo.cjs
uv run --locked --extra sharing --with playwright==1.56.0 python browser_checks.py
.venv/bin/python evaluate.py --gate
.venv/bin/python evaluate.py --offline --transfer
.venv/bin/python benchmark.py
uv audit --locked
npm audit --prefix checks --audit-level=low
```

Erillinen Ollama-testi on `.venv/bin/python evaluate.py --model-audit`. Alla olevat aiempien versioiden komennot ja rajat ovat historiallisia.

## Versio 1.3.0

Paikallinen testisarja läpäisi 95 Python-testiä, 5 Node-testiä ja 15 Chrome-testiä kaikilla valinnaisilla riippuvuuksilla. Erillisessä kevyen asennuksen tarkistuksessa 14 testiä onnistui ja MCP-testi ohitettiin. Kaikki testit käyttivät synteettisiä tietoja.

- Käyttöliittymässä testattiin myös englanninkielistä paikallista lomaketta, tilan arvoa, mobiilinäkymää, työjonoon siirtymistä ja kumpaakin integraatioesikatselua. Kaikkien 24 ohjeen englanninkielisen vastineen olemassaolo tarkistettiin.
- Testattiin MCP-työkalujen luettelo ja kutsut sekä varsinainen stdio-yhteys paikalliseen prosessiin ja verkkoyhteydettömään Compose-konttiin. Pääsovelluksen Docker-kuva alustettiin testikannalla väliaikaistiedostojärjestelmään. Kontissa tarkistettiin staattiset tiedostot, REST-tunnistus, OpenAPI-kuvaus ja molemmat simulaatiot.
- Entra-testit käyttivät paikallisesti allekirjoitettuja testitunnuksia. Oikeaa Entra-ympäristöä, Jiraa tai ServiceNow-palvelua ei kytketty. Ulkopuolista tietoturva-auditointia ei ole tehty.

### Koko haun ja pelkän malliketjun vertailu

| Komennon loppuosa | Oikein | Väärä ensimmäinen ohje | Ohje puuttui |
| --- | ---: | ---: | ---: |
| evaluate.py --offline | 18/18 | 0 | 0 |
| evaluate.py --gate | 96/106 | 0 | 10 |
| evaluate.py --offline --transfer | 4/4 | 0 | 0 |
| evaluate.py --model-audit (Strands) | 1/4 | 0 | 3 |

Kaksi viimeistä riviä käyttävät samoja neljää kysymystä. Suorita erillinen mallitesti komennolla `SUPPORT_STRANDS=1 uv run --locked --extra strands --inexact python evaluate.py --model-audit` paikallisen Ollaman ollessa käynnissä. Testi ohittaa sanahaun ja tarkentavat kysymykset vain testiprosessissa. Se tulostaa JSON-yhteenvedon ja palauttaa virhekoodin, elleivät kaikki vastaukset vastaa odotuksia.

**Mallitesti ei läpäissyt laatukriteeriä.** Oikea tulos oli pidättäytyminen aiheen ulkopuolisessa kysymyksessä. Kolme vektoriosumaa jäi epäselviksi ja yhtä osumaa Qwen ei vahvistanut. Vektorimallia kutsuttiin viidesti ja arviointimallia kerran. Mallipalvelun virheitä ei havaittu. Pieni otos ei kerro yleistä tarkkuutta. Sanahaku on edelleen oletus. Mallitesti on erillinen paikallinen arviointi. Automaattinen julkinen testityönkulku ei edellytä Ollamaa.

## Versio 1.2.0

Paikallisesti läpäistiin 88 Python-testiä kaikilla lisäosilla, 4 Node-testiä ja 13 Chrome-selaintestiä. Selaintestit avaavat myös haun vaiheet paikallisessa palvelussa ja esittelyn mobiilinäkymässä.

- `.venv/bin/python evaluate.py --gate` tulostaa JSON-yhteenvedon ja palauttaa virhekoodin, jos 106 synteettisestä tapauksesta alle 96 vastaa odotusta, yksikin ensimmäinen osuma on väärä tai tulee palveluvirhe. Sama komento lisättiin CI-työnkulkuun. Paikallinen tulos oli 96 odotettua, 10 puuttuvaa ja 0 väärää. Odotettuihin lasketaan myös onnistuneet pidättäytymiset. Testi ei käytä malleja.
- `.venv/bin/python evaluate.py --offline --audit` näyttää tapauskohtaiset tulokset ja vaatii täyteen onnistumiseen kaikki 106. Pienempi `--offline`-vertailu onnistui 18/18.
- `uv run --locked --extra strands --inexact python evaluate.py --strands-check` tarvitsee paikallisen Ollaman ja molemmat mallit. Se ohittaa sanahaun testissä ja käyttää KB-001-ohjetta itseään kysymyksenä muistikannassa. Onnistuminen edellyttää molempia vaiheita ja oikeaa lähdetunnusta. Tämä on ketjun toimintatesti, ei arvio uusien kysymysten ymmärtämisestä.
- Intel-Macin kahdessa kokeessa molemmat vaiheet valmistuivat 72,22 ja 73,90 sekunnissa. Jälkimmäinen ajo tehtiin uudella testikomennolla. Strands 1.70.0 käynnisti työnkulun kerran kummassakin kokeessa, vektorimallia kutsuttiin kahdesti ja arviointimallia kerran.
- [Ohjaustestit](test_routing.py) vertaavat suoraa ja Strands-reittiä samoilla mallivastauksilla. Asenna kaikki lisäosat komennolla `uv sync --locked --all-extras` ennen koko testisarjaa. SDK:ta vaativat kaksi testiä ohitetaan kevyessä asennuksessa.

## Versio 1.1.0

Paikallinen testisarja sisältää 83 Python-testiä, 4 Node-testiä ja 13 Chrome-selaintestiä. Uudet tarkistukset kattavat muun muassa ylläpitäjän mittarin käyttöoikeuden, hakumenetelmän, laskurien tietosisällön, palaute-ehdotuksen ja häiriöryhmän aikarajan, tilan ja eri omistajat.

### Kertamittaukset paikallisella Ollamalla

Synteettinen muistitietokanta ja mallihaku sallittuna. Sanahaku löysi tulostinohjeen 1 millisekunnissa. ”Asiakirjan siirto keskeytyy” vei 34,56 sekuntia sisältäen ohjeiden vektoroinnin. ”Esitys pimeni” vei 2,43 sekuntia valmiilla indeksillä. Kumpikin vektoriosuma jäi epäselväksi, joten arviointimallia ei kutsuttu.

Erillisessä toimintatestissä ohitettiin sanahaku ja syötettiin KB-001-ohjeen otsikko, hakusanat ja ratkaisu sellaisinaan. Kaksi qwen3-embedding:0.6b-kutsua ja yksi qwen2.5:3b-kutsu tuottivat hyväksytyn osuman 71,02 sekunnissa. Tämä tarkistaa malliketjun toiminnan. Aineisto ei riitä tarkkuuden tai tyypillisten vasteaikojen arviointiin.

## Versio 1.0.0

Paikallisesti läpäistiin 80 Python-testiä kaikilla lisäosilla, 4 Node-testiä ja 13 Chrome-selaintestiä. Testit kattavat muun muassa roolirajaukset, salatun siirron, väärän salasanan, vieraan avaimen, muutetun sisällön, vanhentuneen hyväksynnän sekä raportoinnin. Tulostus testattiin selaimen tulostustyyleillä ja PDF-tulosteella. Käyttöjärjestelmän tallennusikkunaa ei automatisoitu.

Erillisellä testikannalla kokeiltiin alustusta, esimerkkituonnin perumista, kahden ohjeen hyväksyntää ja allekirjoitusavaimen luontia. Esittelyn molemmat roolit tarkistettiin 320, 375, 768 ja 1024 pikselin leveyksillä. Paikallinen päivitys kokeiltiin varmuuskopion jälkeen ilman verkkolatauksia. Ulkopuolista tietoturva-auditointia ei tehty.

Intel-based Mac, 8 Gt RAM, macOS ja Python 3.12. Vain kuvitteellista aineistoa.

## Versio 0.9.0

### Suomenkielinen haku

[Arviointitiedostossa](arviointi.tsv) on 106 eri kysymystä. Kullekin 24 ohjeelle on neljä tapausta. Kymmenelle aiheen ulkopuoliselle kysymykselle odotetaan tyhjää tulosta. Aineisto kirjoitettiin ennen uuden hakulogiikan toteutusta. Se on synteettinen ja saman kehitystyön yhteydessä laadittu. Kyseessä ei ole ulkopuolinen käyttäjätesti. Testi tarkistaa tiedoston SHA-256-tiivisteen.

| Kehitysvaihe | Oikein | Väärä ensimmäinen ohje | Ohje jäi puuttumaan |
| --- | ---: | ---: | ---: |
| 0.8.0, 18 ohjetta ilman mallia | 40 | 1 | 65 |
| Kuusi uutta ohjetta, vanha haku | 47 | 1 | 58 |
| Ensimmäinen kielisääntöjen kokeilu, molemmat hakutavat | 92 | 1 | 13 |
| Korjattu avainsanahaku | 96 | 0 | 10 |
| Korjattu haku Ollaman kanssa | 96 | 0 | 10 |

Ensimmäisen ajon jälkeen tarkastettiin yksittäisiä virheitä. Tuotenimet kuten Windows Update ja Company Portal olivat peittyneet henkilönniminä. Yleinen ilmaus ”ruutu” ohitti webkameran. Korjaukset suosivat tarkkoja laitenimiä ja tunnistavat myös sanavartalon ilman päätettä. Lopputulos 96/106 on kehitysaineiston tulos. Se sisältää 86 oikeaa ohjeosumaa ja 10 oikeaa pidättäytymistä. Kymmenen IT-kysymystä jäi ilman suoraa ohjetta, esimerkiksi mikrofonin kohina, C-aseman tilavaroitus ja jaetun kansion oikeudet. Tarkentavasta kysymyksestä ei anneta pistettä ennen varsinaista osumaa.

Avainsanahaku vei noin 0,03 sekuntia koko sarjalle. Paikallinen malliketju vei 85,18 sekuntia, joista hitain kysymys 50,25 sekuntia. Mittaus tehtiin yhdellä Intel-Macilla peräkkäin. Selainta ja kirjautumista ei laskettu mukaan. Avainsanaosumat ohittavat mallit. Tuloksia ei voi yleistää kaikkiin tukipyyntöihin.

```sh
.venv/bin/python evaluate.py --offline --audit
.venv/bin/python evaluate.py --audit
```

Arviointikomento palauttaa arvon 1, jos yksikin tavoite puuttuu. Automaattinen regressiotesti sallii tunnetut puuttuvat osumat, vaatii vähintään 96 oikeaa ja hylkää väärät ensimmäiset ohjeet. Uuden mallin arviointiin tarvitaan erillistä, aiemmin käyttämätöntä aineistoa.

### Toiminnalliset testit

Paikallisesti läpäistiin 75 Python-testiä kaikilla lisäosilla, 4 Node-testiä ja 11 Chrome-testiä. Aja version 0.7.0 kohdalla olevat testikomennot. Uudet testit kattavat sanamuotoja, kirjoitusvirheitä, peittosuodatusta, tarkennuksen rajauksen, tiedotteen käyttöoikeuksia, vanhenemista, samanaikaisia muutoksia ja istunnon aikakatkaisua. Chrome kokeilee tarkennuksen ja tiedotteet sekä esittelyssä että kirjautuneessa palvelussa. Testit eivät mittaa kapasiteettia yrityksen verkossa. Dockeria ja pilviympäristöä ei testattu tässä julkaisussa.

## Versio 0.8.0

66 Python-testiä (kaikki lisäosat), 4 Node-testiä ja 7 Chrome-testiä läpäistiin paikallisesti. Selaimessa kokeiltiin muun muassa ylläpitäjän sanastomuutosta, palautteen näkymistä tilastoissa ja vertailua saman aiheen avoimeen pyyntöön. Väliaikaisessa tietokannassa tarkistettiin vanheneminen ja uusiminen, roolit, palautetunnisteen kertakäyttöisyys, tilastojen aikarajat, poistojen esikatselu, aktiivisten tapausten säilyminen ja se, ettei poistetun pyynnön numeroa käytetä uudelleen. Tuotantodataa ei poistettu. Koko varmistusajastimen vuorokausikiertoa ei odotettu.

### Löytääkö haku oikean ohjeen?

```sh
.venv/bin/python evaluate.py --offline
.venv/bin/python evaluate.py
.venv/bin/python evaluate.py --offline --transfer
.venv/bin/python evaluate.py --transfer
```

Samat kysymykset ajetaan muistitietokannassa yksi kerrallaan. Oikeaksi lasketaan odotettu ensimmäinen ohje tai perusteltu osumatta jääminen aihepiirin ulkopuolella. Puuttuva ohje, väärä ohje ja palveluvirhe erotellaan. Poistumiskoodi 1 tarkoittaa vähintään yhtä poikkeamaa. GitHub Actions ajaa vain 18 perustapauksen testin ilman malleja. Muut yllä olevat ajot ovat erillisiä laatumittauksia.

Ensimmäiset 14 tapausta tuottivat avainsanoilla 12 ja Ollaman kanssa 13 oikeaa. Yhteen sähköpostihakuun kului 41,1 sekuntia. Kahden sanastokorjauksen ja neljän uuden kysymyksen jälkeen molemmat saivat 16/18. Malliavusteinen ajo kesti 32,0 sekuntia. Tallennustilaa ja kameraa koskevat sanamuodot puuttuivat yhä. Ne lisättiin yleiseen sanastoon.

Lopullinen 18 kysymyksen sarja mittaa tunnettujen tapausten toimivuutta. Sanastoa kehitettiin juuri näillä esimerkeillä. Erillinen neljän kysymyksen sarja kokeilee kolmea uutta muotoilua ja yhtä asiaankuulumatonta kysymystä. Sen perusteella ei muutettu hakusanoja. Aineisto on liian pieni yrityskäytön tarkkuuden arviointiin.

| Lopullinen aineisto | Avainsanat | Avainsanat ja paikallinen Ollama |
| --- | --- | --- |
| 18 tunnettua tapausta | 18/18, alle 0,01 s | 18/18, 31,27 s |
| 4 erillistä kokeilua | 1/4, alle 0,01 s | 1/4, 45,60 s |

Ajat ovat kaikkien hakujen yhteisaikoja ilman selainta ja kirjautumista. Mallit olivat qwen3-embedding:0.6b ja qwen2.5:3b. Avainsanaosuma ohittaa molemmat mallit. Kun avainsana puuttuu, vektorihaku voi hylätä ehdokkaan jo ennen luokittelua. Tulokset koskevat koko hakuketjua.

Molemmilla tavoilla lomapäiviä koskeva kysymys jätettiin oikein ilman ohjetta. Uudet muotoilut mikrofonista, levytilasta ja etäverkosta jäivät ilman sopivaa ehdotusta. Vääriä ensimmäisiä ohjeita ei tullut. Aineisto ei osoita mallin yleistä hyödyttömyyttä tai luotettavuutta. Käytännössä epäselvässä tilanteessa käyttäjän on voitava siirtyä nopeasti tukipyyntöön.

## Versio 0.7.0

Paikallinen ajo kaikilla lisäosilla läpäisi 58 Python-testiä, 4 Node-testiä ja 5 Playwright-testiä. Ruff ja ohjelmakoodista muodostetun selainluettelon vertailu läpäistiin. Selaintestit käyttävät asennettua Google Chromea, väliaikaista SQLCipher-kantaa, satunnaista testitunnuksen salasanaa ja paikallisia portteja. Testit eivät tarvitse käyttäjän selainprofiilia, mallipalvelua tai pilvitunnuksia.

| Chrome-testi | Mitä tarkistetaan |
| --- | --- |
| Suora tukipyyntö | Ehdotus ilmestyy ja poistuu tekstin vaihtuessa. Kirjoittaminen ei luo pyyntöä. |
| Itsepalvelu 375 pikselin leveydellä | Puhekieli löytää ohjeen. Onnistunut itsepalvelu säilyttää avointen määrän. |
| Käyttäjä ja tukihenkilö | Kirjoitusvirhe, luonnoksen korjaus, vahvistus, ratkaisu, sisäisen merkinnän rajaus omassa näkymässä ja sivun lataus uudelleen. |
| Ei osumaa | Tunnisteen suodatus, tekstin turvallinen näyttö ja siirtyminen luonnokseen kahden ohituloksen jälkeen. |
| Paikallinen kirjautuminen | Ohjehaku, luonnoksen tyhjennys, tarkistusikkuna, tallennuksen peruminen ja vahvistus sekä omien pyyntöjen haku. |

```sh
uv sync --locked --all-extras --no-build
.venv/bin/python -m unittest
.venv/bin/python demo_catalog.py --check
node --check ui.js && node --test test_demo.cjs
uv run --locked --with playwright==1.56.0 python browser_checks.py
```

Selaintestit sallivat sivun verkkopyynnöt vain testipalvelimelle. Esittelyssä sallitaan sivu, tyylit ja komentosarjat. Testit tarkistavat myös selaimen ohjelmavirheet. Mallit on korvattu testivastauksilla. Ajo ei mittaa oikean mallin tarkkuutta tai suorituskykyä. Muita selaimia, tuotantoverkkoa ja yrityksen omia ohjeita ei testattu.

## Versio 0.6.0

- Kaikilla lisäosilla 56/56 Python-testiä hyväksyttiin. Perusasennuksessa 55 hyväksyttiin ja yksi valinnainen testi ohitettiin. Uusi HTTP-testi tarkistaa roolirajat, muistiinpanon näkymättömyyden pyytäjälle, laiteviitteet ja rinnakkaisten tallennusten ristiriidat.
- Selaimessa kokeiltiin julkista esittelyä ilman kirjautumista. Pyynnön #1048 vastuunotto nosti omien avoimien määrän yhdestä kahteen. Ratkaisu nosti ratkaistujen määrän kolmesta neljään. Tarkistettiin sisäinen merkintä, laitteen kaksi pyyntöä ja palautuminen sivun latauksella. Paikallisesti kokeiltiin kirjautumista tukihenkilönä ja uuden pyynnön tallennusta erilliseen salattuun testikantaan.
- Neljä Node-testiä kattavat esittelyn tilamuutokset, laitelinkin, julkaistavan hakemiston sisällön ja jäljellä olevan ajan esityksen. Aika pyöristetään ylöspäin minuuttiin. Työjono käyttää selaimen kelloa ja päivittyy näkymää ladattaessa.
- [GitHub Actions](https://github.com/jkustaa/it-support-assistant/actions/workflows/test.yml) ajaa testit Linuxissa. Testit eivät tarvitse Ollamaa tai AWS-tunnuksia. Selaintarkistus on käsin toistettava. Tässä versiossa ei tehty kuormitustestiä, ulkopuolista tietoturva-auditointia tai uutta pilvi- tai Docker-koetta.

```sh
uv sync --locked --all-extras --no-build
.venv/bin/python -m unittest
node --check ui.js && node --check docs/desk.js && node --test test_demo.cjs
```

## Versio 0.5.0

| Ympäristö | Tulos |
| --- | --- |
| Python 3.12 ja molemmat lisäosat | 55 testiä läpäisty |
| Perusasennus ilman pilvilisäosia | 54 läpäisty, yksi allekirjoitustesti ohitettu |
| Docker ilman verkkoa, 1 CPU ja 512 Mt | Alustus, varmuuskopio, palautustesti ja HTTP 200 onnistuivat |
| Docker Compose | Asetukset, rakentaminen, käyttäjä 10001, yksityiset kirjoitettavat taltiot ja sovelluksen tuonti tarkistettu |

Aja testit komennolla `.venv/bin/python -m unittest -v`. Täyteen testisarjaan tarvittavat lisäosat asentuvat komennolla `uv sync --locked --all-extras --no-build`. Testit eivät vaadi AWS- tai Microsoft-tunnuksia. Pythonin Ruff-tarkistus ja JavaScriptin syntaksitarkistus läpäistiin.

- Paikallisessa TOTP-kokeessa tarkistettiin salasanan vaatiminen, käyttöönoton vanheneminen, puuttuvan ja uudelleen käytetyn koodin hylkäys, uusi istunto sekä tapahtumien näkyvyys. Selaimessa avattiin erillisellä testitunnuksella käyttöönottovalinta ja koodivahvistus sekä ylläpitäjän tapahtumat. Fyysistä puhelinta ei käytetty.
- Entran koodinvaihdossa käytettiin paikallista RSA-testiavainta ja jäljiteltyä palveluvastausta. Tarkistettiin allekirjoitetun tunnisteen käsittely, määräaika, kohdesovellus, organisaatio, nonce, selainkytkentä, tilan kertakäyttöisyys sekä paluuosoitteen ja istunnon käsittely. KMS-testissä käytettiin testiasiakasta ja tarkistettiin avainkonteksti, välimuisti ja puutteellisten asetusten hylkäys. Oikeiden palvelujen käyttöoikeuksia tai verkkoliikennettä ei testattu.
- Varmuuskopioissa tarkistettiin salaus, palautus uuteen tiedostoon, ylikirjoituksen esto, rikkoutuneen tiedoston hylkäys sekä seitsemän automaattikopion raja. Ennen paikallista päivitystä tehtiin käsikäyttöinen kopio. Käynnistyksen luoma ensimmäinen automaattikopio läpäisi erillisen palautustestin. Vuorokauden odotusta ei tehty.
- Dockerin muistiraja koski sovellusprosessia, ei Docker Desktopia tai Ollamaa. Koko koneen muistihuippua ja pitkää kuormitusta ei mitattu. AWS-, Entra-, systemd- ja HTTPS-tuotantoympäristöt vaativat erillisen käyttöönottotestin.

## Versio 0.4.0

Aja lukitussa ympäristössä `.venv/bin/python -m unittest -v`. Kaikki 41 testiä läpäisivät. Yhdeksän tietoturvatestiä ajettiin myös erikseen. Testipalvelimen sulkemisessa havaittu resurssivaroitus korjattiin ennen viimeisiä ajoja. Ruff ja JavaScriptin syntaksitarkistus läpäistiin.

| Tarkistus | Havainto |
| --- | --- |
| Salaus | SQLCipher 4.20.0 avasi muunnoksen. Tavallinen SQLite ja väärä avain eivät avanneet testikantaa. Puuttuva kanta tai liian avoimet avaimen oikeudet keskeyttivät avauksen. |
| Omistajuus | Toisen käyttäjän rivejä ja laskureita ei palautettu. Lähetetty omistaja tai rooli ei muuttanut oikeuksia. |
| Rajapinta | Väärä Host, Origin, sisältötyyppi, puuttuva istunto ja virheellinen CSRF torjuttiin. Tunnisteen tyyppi tarkistettiin. Heittomerkin ja puolipisteen sisältävä esimerkkiteksti säilyi normaalina tekstinä haussa ja tallennuksessa. |
| Istunnot | Uloskirjautuminen, vanheneminen, tilin sulkeminen, ensisalasanan vaihto ja kirjautumisraja testattiin. |
| Tapahtumat | Tarkistettiin, että hakuteksti ei päätynyt tapahtumariville. |
| Selain | Erillisessä salatussa testikannassa vaihdettiin ensisalasana, kirjauduttiin uudelleen ja tarkistettiin kaikkien kolmen roolin näkymät. |
| Päivitys | Paikallisessa muunnoksessa säilyi 18 ohjetta. SQLCipherin eheystarkistukset läpäistiin. Varsinaisessa kannassa ei ollut pyyntöjä. Testikannassa tarkistettiin aiemman pyynnön säilyminen. |

HTTP-testit käyttävät paikallista Waitress-palvelinta ja väliaikaisia SQLCipher-kantoja. HTTPS-tilasta tarkistettiin evästeasetukset ja suojaamattoman etäosoitteen hylkäys. TLS-välityspalvelinta, Linux-palveluyksikköä, AWS-ympäristöä, monen käyttäjän kuormaa tai riippumatonta tietoturva-auditointia ei testattu.

## Aiemmat mittaukset versioon 0.3.0 asti

`python3.12 -m unittest -v` läpäisi 33 testiä. Mukana ovat komentorivin tallennus ja peruminen, 18 ohjeen avainsanat, jatkokysymys, mallikutsujen virheet, epäselvä osuma, syötteiden rajat, vanhan tietokannan päivitys, sivutus sekä kahden muokkauksen ristiriita. HTTP-testi avaa hetkeksi paikallisen portin ja tarkistaa myös puuttuvan ja väärän avaimen, vieraan alkuperän, väärän Host-otsakkeen ja sisältötyypin. JavaScriptin syntaksi tarkistettiin komennolla `node --check ui.js`.

`python3.12 evaluate.py` mittaa palvelimen hakufunktion ilman selainta. Yksi paikallinen ajo todellisilla malleilla tuotti seuraavat tulokset.

| Kysymys | Tulos | Aika |
| --- | --- | ---: |
| Tulostin ei tulosta | KB-001 | 0,001 s |
| Ulkoisen näytön kuva puuttuu | KB-002 | alle 0,001 s |
| Langattomaan verkkoon yhdistäminen epäonnistuu | KB-004 | alle 0,001 s |
| Kokouksessa muut eivät kuule minua | KB-003 | alle 0,001 s |
| Sähköpostini ei päivity | KB-006 | 47,003 s |
| Kahvinkeitin vuotaa | ei osumaa | 2,796 s |

Ensimmäiset neljä hakua eivät kutsuneet malleja. Viides sisälsi ohjeiden vektoroinnin ja mallin tekemän luokittelun. Kuudes käytti valmiita ohjevektoreita. Ensimmäisessä kokeilussa malli hylkäsi sähköpostiohjeen. Tarkennettu luokitteluohje auttoi tässä ajossa.

Nämä ovat kehityksen aikana käytettyjä esimerkkejä. Niistä ei voi päätellä yleistä osumatarkkuutta. Kosinisamankaltaisuuden raja 0,50 ja ero toiseksi parhaaseen 0,10 ovat kokeellisia. Avainsanat voivat osua myös kielteisiin ilmauksiin. Seuraava arviointi tarvitsee erillisen aineiston, jossa on kirjoitusvirheitä, useita oireita ja aihepiirin ulkopuolisia kysymyksiä.

## Selaintesti

Erillisessä väliaikaisessa tietokannassa avattiin työtila, haettiin tulostusohje KB-001, avattiin valmiiksi luotu testipyyntö, muokattiin kuvausta ja vahvistettiin tallennus. Uudelleen avattaessa näkyivät muutettu teksti ja versio 2. Uuden pyynnön tallennus tarkistettiin automaattitesteissä. Työpaikan palvelinta, monen käyttäjän kuormaa tai riippumatonta tietoturva-auditointia ei testattu.

## Versio 0.2.0

Uudet testit kattavat tavoiteajan tarkan rajan, odotustilan ja prioriteetin vaihdon, ratkaisuarkiston haun, uudelleenavauksen, puutteellisten tietojen hylkäyksen, ratkaisuajan säilymisen tekstiä korjattaessa, koko rekisterin yhteenvedon sekä saman kysymyksen toiston. Mallimittaukset yllä ovat versiosta 0.1.0.

Selaimessa kokeiltiin keinotekoisella aineistolla tulostinohjetta ja vastausta ”Ei auttanut”. Ohje näkyi kerran ja keskustelu päättyi lomakkeeseen. P3-pyyntö muutettiin P2-pyynnöksi, kirjattiin ratkaisu ja tarkistettiin arkistosta merkintä ”Ajallaan”. Yhteenvetolaskenta testattiin automaattisesti.

## Versio 0.3.0

11 uutta testiä tarkistavat tunnistetietojen peiton, mallin syötteen, tallentamattoman yhteenvedon, keskustelusta poimittavat tiedot, tilastot, ohjeen hyväksymisen ja poistamisen, semanttisen haun aineistorajan, keskeneräisen pyynnön hylkäyksen, verkkotoiminnon oletusrajan, lähde-esikatselun ehdot ja paikallisen IP-osoitteen torjunnan. Verkkotestit käyttävät testivastauksia. Mallia jäljittelevä testi varmistaa, että hyväksytty kortti osallistuu vektorihakuun ja yksityinen ratkaisuteksti jää ulkopuolelle.

- Uusi `evaluate.py`-ajo samoilla kuudella kysymyksellä osui kaikkiin odotuksiin. Ensimmäiset neljä aikaa pyöristyivät 0,000 sekuntiin, sähköpostihaku kesti 42,547 s ja puuttuva osuma 2,570 s. Uusien korttien vektorointi kasvattaa odotusta. Muistin huippukulutusta ei mitattu.
- Molemmat Apple-lähteet avattiin erikseen oikealla HTTPS-yhteydellä. Selainkokeilussa tarkistettiin kameraohjeen esikatselu ilman hyväksyntää.
- Erillisessä väliaikaisessa tietokannassa käyttöliittymä peitti testisähköpostin, ehdotti P1-luokkaa, näytti tilastot ja löysi käyttäjän hyväksymän ohjekortin hakusanalla. Testi ei kirjoittanut varsinaiseen tukipyyntörekisteriin.
- Pythonin Ruff-tarkistus ja JavaScriptin syntaksitarkistus läpäistiin. Peiton kattavuutta ei ole todennettu oikeilla henkilötiedoilla. Käytä vain kuvitteellista aineistoa.
