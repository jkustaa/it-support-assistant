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

## Versio 0.3.0 · tietovirrat ja rajat

- **Selain ja paikallinen palvelin.** Lomakkeen ja viestin alkuperäinen teksti kulkee paikalliselle palvelimelle peittoa varten. Säännöt tunnistavat esimerkiksi sähköpostiosoitteita, IPv4-osoitteita, puhelinnumeroita, eräitä nimiä, henkilötunnuksia ja tunnistesanojen jälkeisiä arvoja. Tunnistus voi peittää liikaa tai jättää tietoja näkyviin. Kyseessä ei ole taattu anonymisointi. Vanhoja tietokantarivejä ei muokata automaattisesti.
- **Ollama.** Paikallinen mallipalvelu saa tarvittaessa peitetyn kysymyksen sekä perusohjeita ja hyväksyttyjä lisäohjeita. Keskustelun koko historiaa, tukipyyntörekisteriä ja valmistajan sivun raakatekstiä ei lähetetä mallille. Malli ei voi kutsua työkaluja eikä päättää tallennuksesta.
- **Ulkoinen lähde.** Oletus on pois päältä. Kun SUPPORT_WEB=1, kirjautunut käyttäjä voi käynnistää HTTPS-haun. Vain kaksi kiinteää support.apple.com-polkua hyväksytään. Palvelin valitsee osoitteen ennalta määritetystä luettelosta, tarkistaa IP-osoitteen julkisuuden ja TLS-varmenteen sekä hylkää uudelleenohjaukset. Pyyntöön ei kopioida selaimen käyttöavainta, evästeitä tai käyttäjän tekstiä. Palveluntarjoaja näkee muun muassa lähdeosoitteen, ajankohdan ja valitun artikkelin. Myös DNS-kysely voi näkyä verkon ylläpidolle.
- **Sisällön rajaus.** Yksi verkkohaku kerrallaan, seitsemän sekunnin yhteyskohtainen socket-aikakatkaisu, enintään 1 000 000 tavua HTML:ää ja 3 500 merkin tekstiesikatselu. Aikakatkaisu ei ole koko haun ehdoton aikaraja. Palvelin säilyttää viimeisen esikatselun SHA-256-tiivisteen ja ajankohdan muistissa. Hyväksyntä vaatii tuoreen esikatselun tai ratkaistun pyynnön voimassa olevan version. Tarkista itse lähteen paikkansapitävyys ja tiivistelmä. [OWASP käsittelee epäluotettavan sisällön riskejä](https://genai.owasp.org/llmrisk/llm01-prompt-injection/).
- **Poistaminen.** Ohjekortin poistaminen vaikuttaa uusiin hakuihin. Aiemmat vastaukset, jo käynnissä oleva haku ja varmuuskopiot voivat sisältää ohjetta. Vektorimuisti siivotaan seuraavassa semanttisessa haussa tai prosessin päättyessä. Tietokannan rivin poistaminen ei takaa fyysistä ylikirjoitusta.

Kaikki tehtävät toimivat saman Python-prosessin oikeuksilla. Moduulirajat eivät eristä käyttöjärjestelmätasolla. Työpaikkakokeilussa pidä verkkohaku pois päältä, ellei sille ole hyväksyntää. Ennen tuotantoa sijoita noutaja erilliseen ympäristöön ilman pääsyä tietokantaan ja rajaa ulosmenevät yhteydet myös verkkotasolla.
