# Tietoturva ja käyttörajat

Tämä versio on yhden käyttäjän harjoitusympäristö kuvitteelliselle aineistolle. Luottamus perustuu yksityiseen käyttöjärjestelmätiliin, suojattuun projektihakemistoon ja paikalliseen Ollama-asennukseen. Käytä omistajan hallitsemaa hakemistoa. Älä suorita pääkäyttäjänä.

| Riski | Toteutus | Jäljelle jäävä rajoite |
| --- | --- | --- |
| Vieras verkkosivu lukee pyynnöt | Vain 127.0.0.1, tarkka Host ja Origin, JSON ja satunnainen 256-bittinen käyttöavain | Sama käyttäjätili pääsee tiedostoihin suoraan |
| Syöte tulkitaan koodiksi | SQL-parametrit, tekstinä renderöinti, CSP, sallitut staattiset tiedostot | Selaimen laajennukset ja päätelaitteen suojaus jäävät ylläpidolle |
| Malli keksii haitallisen toimintaohjeen | Mallilta kelpaa vain totuusarvo. Lähde tulee tietokannasta | Väärä ohje voi silti tulla valituksi. Tarkista lähde |
| Kahden välilehden muutokset törmäävät | Päivitys tarkistaa rivin version samassa SQL-lauseessa. Ristiriita palauttaa HTTP 409 | Muutoshistoriaa ei säilytetä |
| Tiedot jäävät näkyville | Ei sovelluksen HTTP-käyttölokia, vastauksissa no-store, käyttöliittymän lukitus | SQLite on salaamaton. Tarkista myös Ollaman omat lokit, selaimen asetukset ja varmuuskopiot |

## Avaimen elinkaari

Palvelin luo jokaisella käynnistyksellä uuden access.key-tiedoston. Unixissa tietokannan ja avaimen tavoiteoikeus on 0600. Käyttöliittymä pitää avaimen muistissa ja lähettää sen Authorization-otsakkeessa. Lukitus päivittää sivun ja hävittää keskeneräisen työn. Selainajastin voi viivästyä taustalla. Lukitus ei mitätöi kopioitua avainta. Jos avain paljastuu, pysäytä palvelin ja käynnistä se uudelleen. Tarkista myös leikepöydän historia.

## Rajattu palvelinkokeilu

Käytä vain organisaation hyväksymää palvelinta ja synteettistä aineistoa. Käynnistä sovellus omalla eristetyllä Unix-tilillä palvelimella README-ohjeen mukaan. Pidä Ollama samalla koneella paikallisessa osoitteessa. Varmista palvelimen tunniste ylläpidolta. Muodosta omalta koneelta SSH-tunneli, kun paikallinen portti 8765 on vapaa.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:8765 kayttaja@palvelin
```

Avaa selaimessa http://127.0.0.1:8765/ ja käytä palvelimella luotua avainta suojatun yhteyden kautta. Sulje tunneli käytön jälkeen. Älä julkaise portteja 8765 tai 11434 verkkoon. Tunneli ei lisää käyttäjäkohtaista valtuutusta. Tätä etäkokoonpanoa ei ole testattu työpaikan ympäristössä.

## Ennen oikeaa käyttöä

Tarvitaan organisaation tietosuojan arviointi, käyttäjäkohtainen tunnistautuminen ja valtuutus, valvonta, suojattu tuotantopalvelin, auditointiloki, salattu tallennus, säilytysajat ja palautusharjoitus. Älä jaa nykyistä avainta tiimille. Älä lisää tukipyyntöjä, avaimia tai lokitietoja GitHubin virheilmoituksiin.

## Verkkohaku ja agentit tulevaisuudessa

Versiossa 0.2.0 ei ole verkkohakua eikä itsenäisiä agentteja. Arkiston sisältöä ei lisätä mallin hakuaineistoon. Käyttöavaimen haltija voi lukea kaikki ratkaisut ja muokata niitä. Ratkaisut ovat osa samaa tietokantaa kuin pyynnöt.

Mahdollinen seuraava kokeilu olisi erillinen ohjeiden tuontipalvelu. Se saisi lukea vain ylläpitäjän hyväksymiä valmistajien ohjesivuja. Palvelulle ei annettaisi pääsyä tukipyyntöihin, käyttöavaimeen tai sisäverkon palveluihin. Ulospäin lähtevä liikenne rajattaisiin myös verkkotasolla. Sivun sisältö käsiteltäisiin epäluotettavana aineistona. Tukihenkilö tarkistaisi ohjeen, lähdeosoitteen ja päiväyksen ennen paikallista julkaisua.

Hakua, luokittelua ja kirjaamista voi kokeilla erillisinä peräkkäisinä tehtävinä samalla mallilla. Jokaisella olisi rajattu syöte, tarkistettava tulos ja enintään yksi yritys. Malli ei saisi suorittaa komentoja eikä kirjoittaa tietokantaan. Vain sovelluksen vahvistettu työnkulku saisi tallentaa muutokset.

Taustaa ulkoisten sisältöjen vaikutuksesta mallin toimintaan on [OWASPin kuvauksessa](https://genai.owasp.org/llmrisk/llm01-prompt-injection/).
