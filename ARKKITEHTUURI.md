# IT Support Assistant 1.6.0

## Ohjatut tarkistukset

Paikallinen käyttöliittymä ja selainharjoitus käyttävät yhteistä docs/suggest.js-tiedoston diagnostic-funktiota. Polku rajautuu neljään julkiseen ohjetunnukseen. Kysymykset ja kokeilun tila käsitellään selaimessa. Palvelimen käyttöoikeudet ja vahvistus säilyvät ennallaan. Monen osuman tilanteessa polkua ei aloiteta.

## Integraatioraja ja havaittavuus

[bridge.py](bridge.py) lukee käännösvaiheessa muodostetun julkisen ohjekokoelman. REST-käsittelijä tarkistaa tunnuksen ennen ohjeiden lukemista rajapinnasta. Pyyntö käsitellään ennen tietokantayhteyden avaamista. MCP-prosessi käyttää samoja kolmea toimintoa suoraan. Erillisessä kontissa sillä on käytössä vain ohjelmakoodi, ympäristö ja julkinen kokoelma. [Käyttö](INTEGRAATIOT.md).

[performance.py](performance.py) kerää vaiheiden kestot, poikkeukset ja mallikutsut muistissa. Tietosuoja, sanahaku, vektorihaku, osuman arviointi, dokumentointi, luokittelu, häiriöryhmittely ja valmistajaohjeen esikatselu mitataan erikseen. Sisäkkäisten vaiheiden kestot voivat olla päällekkäisiä. Kahden eri työvaiheen mittaus ei tarkoita kahta itsenäistä kielimallia.

Palautekuitin yhteydessä palvelin muistaa hakutavan istuntokohtaisesti enintään 15 minuuttia. Uusi method_ratings-taulu sisältää vain päivän, hakutavan sekä myönteisten ja kielteisten arvioiden määrät. Tilasto kattaa 90 päivää. Palautteen puuttuminen ei tarkoita epäonnistumista. Vanhojen arvioiden hakutapaa ei päätellä jälkikäteen.

## Valinnainen Strands-työnkulku

[Strands SDK](https://github.com/strands-agents/sdk-python) ohjaa saman rajatun ratkaisuhakutehtävän kahta vaihetta. [routing.py](routing.py) käyttää GraphBuilderia ja kahta MultiAgentBase-toteutusta. Mallikutsut kulkevat sovelluksen olemassa olevan Ollama-yhteyden kautta. Sanahaku, tietosuoja ja käyttöoikeudet pysyvät palvelimen vastuulla.

1. Palvelin peittää tunnistettuja tietoja ja kokeilee sanahakua. Osuma, tarkennus tai lomakkeelle ohjaus päättää haun.
2. Mallihaussa palvelin lukee hyväksytyt ohjeet ja varaa prosessin hakulukon. Strands saa kiinteän tehtävätunnisteen. Ensimmäinen vaihe laskee vektoriosumat. Paras ehdokas tarvitsee vähintään 0,50 kosinisamankaltaisuuden ja 0,10 eron painotetuissa pisteissä. Yhteiset hakusanat tuovat enintään 0,15 lisäpistettä. Valinnainen esilaskenta säilyttää julkisten ohjeiden vektorit prosessin muistissa. [Päätökset](ADR.md).
3. Toinen vaihe antaa yhden ehdokkaan Qwenille. Palvelin hyväksyy vain JSON-objektin, jonka ainoa kenttä on relevant ja arvo totuusarvo true. Käyttäjälle palautetaan tallennettu ohje.
4. Näkymä näyttää kiinteät vaihenimet ja tuloksen. Vaihe kertoo aloitetusta työstä. Esimerkiksi virhe mallikutsun aikana näkyy keskeytyksenä.

Kumpikin vaihe voidaan suorittaa enintään kerran. Kahden vaiheen raja ei rajoita erissä tehtävien vektorikutsujen määrää. Työnkulku lisää testattavan haarautumiskohdan ja ylimääräisiä riippuvuuksia. Se ei itsessään paranna osumatarkkuutta. Oletusasennus ja Docker-kuva toimivat ilman SDK:ta.

## Hakujen mittaus ja ryhmittely

Palvelin mittaa chat-haun alusta tuloksen valintaan kuluvan ajan. Keskiarvo sisältää myös tarkennukset ja epäonnistumiset. Verkkoviive selaimelle ja palautekäsittely jäävät ulkopuolelle. Yksi vektorihaku voi vaatia useita kutsuja. Kutsuyritys ei takaa onnistumista. Mallin varaus kertoo hakulukon tilan.

Tilaston avaus ryhmittelee enintään 500 uusimman pyynnön joukosta 30 minuutin sisällä luodut ratkaisemattomat pyynnöt. Tunnistus etsii kuvauksesta yhden palvelun sanastolla VPN, Teams, sähköposti, langaton verkko, tulostus tai OneDrive. Usean palvelun osumat ja omistajattomat pyynnöt ohitetaan. Kolme eri omistajatunnusta riittää havaintoon. Näytetään enintään viisi uusinta numeroa ryhmää kohti. Tunnus ei välttämättä vastaa ilmoittajaa esimerkiksi tuen kirjatessa pyyntöjä muiden puolesta.

## Ohjeiden siirto asennusten välillä

Palvelin allekirjoittaa valitut ohjeet Ed25519-avaimella. Selain käyttää [Web Crypto -avaimenjohdosta](https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto/deriveKey) (PBKDF2-SHA256, 600 000 kierrosta) ja AES-GCM-256-salausta. Vastaanottaja purkaa salauksen selaimessa. Palvelin tarkistaa luottamuslistan, allekirjoituksen ja rakenteen esikatselussa sekä hyväksynnässä. Istuntoon ja sisältöön sidottu HMAC-tunniste vanhenee kymmenessä minuutissa. Valitut ohjeet tallennetaan yhdessä tietokantatapahtumassa. [Käyttö ja rajat](OHJEPAKETIT.md).

Tavoite on ratkaista yleinen IT-ongelma mahdollisimman vähällä vaivalla. Jos käyttäjä tarvitsee ihmistä, hän voi hypätä suoraan lomakkeelle. Tukihenkilö saa käyttäjän tarkistaman kuvauksen, vaikutuksen ja kokeillut vaiheet.

## Kaksi käyttöympäristöä

```mermaid
flowchart TD
    subgraph Esittely
      G[GitHub Pages] -->|Julkiset tiedostot| D[Selaimen esimerkit]
      D --> M[Väliaikainen työjono]
    end
    subgraph Sisäinen palvelu
      U[Selain] -->|Kirjautuminen ja istunto| A[Waitress ja Python]
      A --> R{Rooli ja CSRF-tarkistus}
      R --> H[Ohjehaku]
      R --> T[Tukipyynnöt ja laitteet]
      R --> I[Häiriötiedotteet]
      H -->|Hyväksytyt ohjeet| B[(SQLCipher)]
      H -->|Epävarma haku| O[Valinnainen paikallinen Ollama]
      T --> B
      I --> B
      B --> V[Tarkistetut salatut kopiot]
    end
```

[Esittely](https://jkustaa.github.io/it-support-assistant/) käyttää samoja työjonon ja ohjehaun käyttöliittymäkomponentteja. Roolin vaihto on harjoitus. Julkisella sivulla ei ole yhteyttä sisäiseen järjestelmään. [Selainluettelo](demo_catalog.py) muodostetaan lähdekoodin julkisista vakioista. Vienti ei lue tukipyyntöjä tai paikallisia lisäohjeita.

## Miksi juuri nämä ratkaisut?

| Tarve | Valinta ja vaikutus |
| --- | --- |
| 8 Gt muistia ja Intel-suoritin | Esivalmisteltu sanasto tunnistaa yleiset taivutukset. Selain käsittelee kirjoittamisen aikaiset ehdotukset ilman verkkopyyntöä. Yksinkertainen sanasto voi ohittaa harvinaisia ilmauksia. |
| Ohjeen jäljitettävyys | [Palvelin](app.py) palauttaa lähdetunnuksen ja valmiin ohjeen. Vektorihaku käsittelee kerralla enintään 18 uutta ohjetta. Malli voi vain arvioida ehdotuksen sopivuutta. Väärä osuma on silti mahdollinen. |
| Lyhyt keskustelu | [Suomen kielen säännöt](finnish.py) tunnistavat rajatun joukon epäselviä aloituksia. Yksi valinta erottaa esimerkiksi mikrofonin kuulokkeista. Vastaamattakin voi tehdä pyynnön. |
| Turvallinen työnjako | [Istunnon tarkistus](identity.py) tehdään jokaisella rajapintakutsulla. Pyytäjä näkee omat pyyntönsä, tuki näkee yhteisen työjonon ja ylläpito voi hyväksyä sanaston. Käyttöliittymän piilotetut painikkeet eivät ratkaise oikeuksia. |
| Samanaikaiset muutokset | Tukipyynnön, laitteen ja tiedotteen versio tarkistetaan tallennuksessa. Vanhentunut muokkaus hylätään. Yhden koneen tietokanta ja prosessikohtaiset istunnot rajaavat vaakasuuntaista skaalausta. |
| Organisaation yhteinen häiriö | [Tiedote](incidents.py) julkaistaan rajatulle palvelulle määräajaksi. Työjonon samankaltaisuusehdotus ei luo tiedotetta. Julkaisusta vastaa tukihenkilö. |

## Esimerkkitilanne rekrytoijalle

1. Avaa esittely ja kirjoita ”Ääni ei toimi”. Valitse **Kuulokkeet** ja tarkista ohjeen tunnus.
2. Anna halutessasi palaute ja tee pyyntö. Varmista, että kuvauksessa näkyy valittu tarkennus. Tallenna vain keksittyjä tietoja.
3. Vaihda IT-tukeen. Avaa **Häiriötiedotteen hallinta**, valitse **Teams** ja julkaise harjoitustiedote. Palaa käyttäjänäkymään. Tiedote näkyy ilman uutta keskustelua.
4. Päätä häiriö IT-tuen näkymässä. Vertaa käyttäjän näkemää ratkaisua tukitiimin sisäiseen muistiinpanoon.

## Microsoft-ohjeiden lähteet

Yleisohjeet on kirjoitettu ensitukea varten. Tarkista työpaikan omat käytännöt ennen käyttöönottoa. Linkit ovat lukijaa varten. Sovellus ei hae näitä sivuja käyttäjän keskustelun aikana.

- KB-019 · [Teams-kokoukseen liittyminen](https://support.microsoft.com/en-us/teams/meetings/i-can-t-join-a-meeting-in-microsoft-teams)
- KB-020 · [Office-sovelluksen aktivointi](https://support.microsoft.com/en-us/microsoft-365-activation-licensing/office-install/unlicensed-product-and-activation-errors-in-office)
- KB-021 · [Windows Updaten vianmääritys](https://support.microsoft.com/en-us/windows/deployment/updates-lifecycle/troubleshoot-problems-updating-windows)
- KB-022 · [Microsoft Entra ja ehdollinen käyttö](https://learn.microsoft.com/en-us/entra/identity/conditional-access/troubleshoot-conditional-access)
- KB-023 · [Intune ja laitteen tila](https://learn.microsoft.com/en-us/mem/intune/user-help/check-status-company-portal-website)
- KB-024 · [SharePointin käyttöoikeudet](https://learn.microsoft.com/en-us/troubleshoot/sharepoint/administration/sharepoint-online-inaccessible)

[Toistettavat mittaukset](TESTAUS.md) · [Tietoturva ja säilytysajat](SECURITY.md) · [Palvelinkäyttö](PALVELIN.md)

## Hälytysten vastaanotto

[Erillinen HTTP-prosessi](INTEGRAATIOT.md#alertmanager) käyttää samaa pyynnön luontia ja tapahtumahistoriaa kuin työpöytä. Palautuminen nostaa versionumeroa, jolloin aiemmin avattu muokkaus vaatii uudelleenlatauksen. Käyttäjäroolin omistajarajaus sulkee automaattiset pyynnöt sen näkymästä.
