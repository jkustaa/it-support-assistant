# Tietoturva 1.6.0

## Vertailu ja ohjattu keskustelu

Julkiset mittaukset käyttävät vain lukittuja synteettisiä kysymyksiä ja muistissa alustettua esimerkkikantaa. Vianmäärityksen painikkeet käyttävät kiinteitä vaihtoehtoja. Yhteenveto jää muokattavaksi ennen tallennusta. Vertailusivu käyttää paikallisia tiedostoja, estää verkkopyynnöt sisältöturvakäytännöllä ja lisää tekstit DOM-rakenteeseen tekstinä. Julkisten tiedostojen sallittujen nimien luettelo tarkistetaan Node-testeissä.

## Riippuvuudet

CI tarkistaa lukitut Python- ja Node-riippuvuudet myös viikoittain. Version 1.4.0 tarkistuksissa ei raportoitu tunnettuja haavoittuvuuksia. Tarkistukset tarvitsevat verkkoyhteyden. Käytä Intel-Macilla [kevyttä asennusta](KAYTTO-14.md).

## Integraatioiden rajat

[REST ja MCP](INTEGRAATIOT.md) eivät tarjoa pääsyä käyttäjätileihin, tukipyyntöihin, yrityksen omiin ohjeisiin tai ylläpidon mittareihin. REST on oletuksena suljettu. Käytä erillistä satunnaista API-tunnusta ja kierrätä se vaihtamalla palvelimen tiiviste. Rajapinta ei sovellu sellaisenaan ulkoiseen moniasiakaskäyttöön. MCP käynnistyy vain erikseen. Käyttöjärjestelmätason eristykseen on tarjolla verkoton Compose-palvelu.

Entran valinnainen sovellusroolivaatimus tarkistetaan allekirjoitetusta ID-tokenista uuden kirjautumisen yhteydessä. Selaimelta saatu rooli ei anna sovelluksen käyttöoikeuksia. Kieli vaikuttaa esitystapaan. Palvelin käyttää samoja käyttöoikeuksia ja tilakoodeja molemmilla kielillä.

## Valinnainen Strands-haku

Salli mallihaku vain palvelinympäristöstä. Strands-ohjain ei saa tietokantakahvaa, selaimen istuntotunnusta tai kirjoitustyökaluja. Paikalliset funktiot käsittelevät kyselyä ja ohjeita muistissa. Työnkulun tapahtumiin välitetään kiinteä tehtävänimi. Sovellus ei määritä ulkoista telemetrian vientiä. Tarkista palvelimen omat lokitus- ja OpenTelemetry-asetukset erikseen.

Jos SDK puuttuu tai vaihe epäonnistuu, mallihaku keskeytyy. Kyselyä ei lähetetä toiseen palveluun. Älä käytä salaisuuksia testisyötteinä. Malli voi hyväksyä väärän ohjeen. Tarkista sisällöt ennen ohjepankkiin lisäämistä.

## Hakumittarien rajaus

Vain ylläpitäjä saa lukea /diagnostics-rajapintaa. Käyttö kirjautuu tapahtumalokiin. Mittarit ovat prosessikohtaisia laskureita ilman viestejä tai henkilötunnisteita. Häiriöehdotukset lasketaan jo tallennetuista pyynnöistä tuen ja ylläpitäjän /stats-näkymään. Ryhmiä ei tallenneta. Tahallinen palaute tai useat kirjaukset voivat vääristää tilastoa. Vahvista häiriöt ja ohjemuutokset käsin.

## Ohjeiden luottamus ja raportit

[Siirto-ohje](OHJEPAKETIT.md). Palvelin tarkistaa ylläpitäjäroolin myös suorissa pakettikutsuissa. Käyttöliittymän muokkaaminen ei muuta istunnon roolia. Rajaa myös palvelutili, ympäristöasetukset ja avaintiedostot. Sovelluksen ylläpitäjä on luotettu sisällön hyväksyjä. Ratkaisu ei edellytä kahta eri hyväksyjää.

Palvelin näkee ohjeiden selvätekstin. Selain salaa tiedoston paikallisesti. Salasana ei siirry palvelimelle. Raportit ovat selväkielisiä ja voivat sisältää henkilötietoja. CSV-vienti käsittelee kaava-alkuja, mutta taulukkolaskentaohjelmien tulkinta vaihtelee. Tuo kentät tekstinä ja tarkista sisältö ennen jakamista. [OWASP ja CSV](https://owasp.org/www-community/attacks/CSV_Injection).

## Häiriötiedotteet ja hakusanat

Sisäisen palvelun tiedotteet näkyvät kirjautuneille. IT-tuki ja ylläpito voivat luoda, päivittää tai päättää tiedotteen. Palvelin sallii vain määritellyt palvelut, tilat ja kestot. Tiedotteisiin ei voi kirjoittaa vapaata tekstiä tai liittää tukipyyntöä. Palvelukohtainen versio ehkäisee toisen muokkaajan muutosten ylikirjoitusta. Tiedotteen päättyessä tai vanhentuessa se jää pois seuraavasta tilannehausta. Viimeinen tila ja versionumero säilyvät tietokannassa. Julkaisijan tunnus ja toimenpide kirjataan valvontalokiin.

Tiedotteiden automaattinen tarkistus ei pidennä istunnon käyttöaikaa. Taustavälilehti tai avoin tiedote-editori voi näyttää vanhaa tietoa. Julkinen harjoitus ei lähetä tiedotteita muille kokeilijoille. Henkilönnimien peittosuodatin tunnistaa muutaman täsmällisen tuotenimen kuten Windows Update ja Company Portal. Peitto on edelleen epätäydellinen.

## Säilytysajat

**Tukipyyntöjä ei poisteta oletuksena.** Ensikäynnistyksen jälkeen ylläpitäjä voi tarkistaa esimerkiksi 365 päivän vaikutuksen. Komento näyttää lukumäärän eikä poista tietoja.

```sh
.venv/bin/python manage.py retention-preview 365
```

Ota ajastus käyttöön vain organisaation hyväksymän säilytyspäätöksen jälkeen. Aseta palveluprosessin ympäristömuuttujaksi `SUPPORT_RETENTION_DAYS` kokonaislukuna 30–3650. Poista asetus ja käynnistä palvelu uudelleen, kun haluat lopettaa ajastuksen. Esikatselu ei lukitse myöhempää kohdejoukkoa.

- Uuden automaattisen kopion palautustarkistuksen jälkeen ohjelma poistaa pysyvästi aktiivisesta kannasta ratkaistut pyynnöt ja niiden tapahtumat, jos sekä ratkaisu että viimeisin merkintä ovat rajaa vanhempia. Ensimmäinen ajo voi tapahtua heti käynnistyksessä. Avoimet pyynnöt säilyvät. Poistettuja numeroita ei anneta uusille pyynnöille samassa kannassa.
- Poisto ei siivoa laitteita, erikseen hyväksyttyjä ohjeita, tunnuksia, valvontalokia, levyltä palautettavia jälkiä tai vanhoja varmuuskopioita. Seitsemän viimeistä automaattikopiota säilytetään. Manuaaliset kopiot säilyvät, kunnes ylläpito poistaa ne. Tarkista säilytys myös palautuksen jälkeen.
- Päivittäiset laskurit sisältävät vastausluokkien määrät ja ohjetunnuksittain myönteisten sekä kielteisten arvioiden määrät. Niihin ei tallenneta viestejä, käyttäjätunnuksia tai istuntotietoja. Yli 90 päivän jakson ulkopuoliset laskurit siivotaan onnistuneen automaattivarmistuksen jälkeen myös ilman tukipyyntöjen poistoasetusta.
- Arvio vaatii kirjautumisen, CSRF-tarkistuksen ja istuntoon sidotun kertakäyttöisen palautetunnisteen. Tunniste kelpaa enintään 15 minuuttia. Uudesta hausta saa uuden tunnisteen. Luvut eivät mittaa yksilöitä. Pienessä ryhmässä ulkopuolinen tieto voi auttaa yhdistämään tapahtumia. Älä käytä lukuja henkilöarviointiin.
- Paikalliset hakusanat ja lisäohjeet vaativat ylläpitäjän vahvistuksen. Vanhentunut ohje jää ylläpitonäkymään, mutta poistuu uusista hauista. Jo näytettyä ohjetta tai käynnissä olevaa hakua ei peruta. Hakusanaan ei saa sisällyttää henkilötietoja. Palaute ei muuta ohjeita tai mallia itsenäisesti.

## Ohjehaku ja tiedon minimointi

Vain julkiset perusohjeet ja sanastot sisältyvät selaimen luetteloon. Esittelyn roolit ovat vapaasti vaihdettavia. Esittelyn kaikki tekstit, myös harjoituksen sisäiset merkinnät, ovat kokeilijan luettavissa. Lomakkeella on rajallinen tunnistesuodatin. Älä syötä oikeaa aineistoa. Pidä organisaation palvelu ja julkinen esittely erillään.

Ollama saa semanttisessa haussa ohjetekstejä ja viimeisimmän peittokäsitellyn kysymyksen. Mallilla ei ole työkaluja, istuntotunnusta tai tietokantayhteyttä. Sovellus tarkistaa hakupisteet ja kahden parhaan osuman eron. Se hyväksyy vain yhden totuusarvokentän sisältävän luokittelun ja hakee näytettävän tekstin ohjepankista. Lämpötila 0 ei osoita vastauksen oikeellisuutta. Osuma voi silti olla väärä tai ohje vanhentunut. Rajaa ohjeet sellaisiin, jotka kaikki kirjautuneet saavat nähdä. Tarkista lähteet ennen hyväksyntää.

Keskustelua ei käytetä automaattiseen oppimiseen. Palvelin käsittelee alkuperäistä viestiä peittotarkistuksessa. Sovelluksen tapahtumalokiin voi jäädä tunnus, aika, toiminto ja pyyntönumero. Vahvistetut tiedot jäävät kantaan ja varmuuskopioihin. Keskustelun tyhjentäminen ei poista tallennettua pyyntöä. Tarkista erikseen käänteisen välityspalvelimen, selaimen ja mallipalvelun lokiasetukset. Estä pyyntöjen sisältöjen lokitus.

Julkaisussa käytetään GitHubin osoitteen piilottavaa noreply-tunnistetta. Älä julkaise henkilökohtaisia sähköpostiosoitteita, ansioluetteloita tai paikallisia aineistoja. Tarkista julkaistavien tiedostojen sisältö sekä Gitin tekijä- ja tallentajatiedot ennen vientiä.

## Julkinen esittely ja tukitiimin tiedot

GitHub Pages julkaisee vain docs-hakemiston. Älä lisää sinne tuotantodataa, tunnuksia, varmuuskopioita tai asetuksia. GitHub palvelee staattiset tiedostot ja vastaanottaa normaalit sivupyynnöt. Sivun CSP estää ohjelmalliset verkkoyhteydet ja lomakkeiden lähetyksen. Esimerkkitiedot ovat selaimessa luettavissa ja muokattavissa. Selainlaajennukset ja selaimen omat toiminnot voivat silti käsitellä syötteitä. Käytä vain keksittyjä tietoja.

Palvelin tarkistaa istunnon, CSRF-tunnisteen ja roolin myös työjonolle, laitteille ja tapahtumille. Kaikki tukihenkilöt ja ylläpitäjät näkevät koko tiimin tiedot. Vastuuhenkilö on työnjakotieto. Sisäiset muistiinpanot tallennetaan salattuun kantaan ja sen varmuuskopioihin. Älä kirjaa salaisuuksia. Rajallinen peittosuodatin ei tunnista kaikkia henkilötietoja. Muistiinpanoille ei ole poistotoimintoa käyttöliittymässä. Sovi säilytysajat ennen tuotantokäyttöä. Tapahtumahistoriaa voi muuttaa tietokannan ylläpitäjä.

Sovellus on monen käyttäjän kokeilu luotetulla isäntäkoneella. Se ei ole riippumattomasti auditoitu tuotantopalvelu. Käytä kuvitteellista aineistoa. [Asennus ja käyttäjäroolit](README.md) · [Palvelinkokeilu](PALVELIN.md)

## Luottamusrajat

- **Selain on käyttäjän hallinnassa.** Kehittäjätyökaluilla voi lukea oman istunnon tiedot ja muuttaa näkymää tai lähtevää pyyntöä. Palvelin tarkistaa jokaisen suojatun reitin istunnon, tilin voimassaolon, roolin ja tarvittaessa omistajan. Palvelin valitsee omistajan istunnosta ja rajaa käyttäjän luettelon, lukemisen ja laskurit tietokantakyselyssä. Vieraan ja puuttuvan pyynnön tunniste käsitellään samalla tavalla. Tuntematon reitti ei saa oikeutta. [OWASP, käyttöoikeuksien tarkistus](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- **Tietokantasyötteet.** Käyttäjän syötteet välitetään SQL-parametreina. Sarakkeet ja tietotyypit päivityksissä tulevat koodin kiinteästä luettelosta. Vanhan kannan vertailussa hyväksytään vain kolme tunnettua taulunimeä. Tekstit näytetään DOM-tekstinä ja CSP rajoittaa sisällön lataamista. Testit eivät todista kaikkien mahdollisten virheiden puuttumista. [OWASP, SQL-injektioiden ehkäisy](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- **Salasanat.** Argon2id, 32 MiB, kolme kierrosta, yksi rinnakkaisuusaste ja kirjaston luoma yksilöllinen suola. Enintään kaksi samanaikaista laskentaa palvelinprosessissa. Minuutin ikkunassa rajoitetaan epäonnistuneita tai kesken olevia yrityksiä viiteen tunnusta ja 40:een prosessia kohden. Paikallisen tunnuksen voi suojata aikaperusteisella kertakäyttökoodilla. Valinnainen Microsoft Entra ID käyttää sille erikseen sidottuja tunnuksia. [OWASP, salasanojen säilytys](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- **Istunnot.** Yksi aktiivinen kirjautuminen tunnusta kohti. Uusi kirjautuminen korvaa vanhan. Palvelin säilyttää istuntotunnisteen tiivisteen RAM-muistissa. Istunto vanhenee 15 minuutissa viimeisestä hyväksytystä API-pyynnöstä ja viimeistään kahdeksassa tunnissa. Selain käyttää HttpOnly- ja SameSite=Strict-evästettä sekä erillistä CSRF-tunnistetta. Palvelin tarkistaa Host- ja Origin-otsakkeet. HTTPS-tilassa eväste on Secure ja nimessä on __Host-etuliite. Käytä paikallista HTTP-tilaa vain luotetulla koneella. Evästeitä ei eristetä portin perusteella. Älä aja epäluotettavia palveluita samassa osoitteessa.
- **Lokit.** Salatussa events-taulussa pidetään enintään 5 000 tapahtumaa. Mukana ovat kirjautumiset, valitut valtuutetut pyynnöt ja hylkäykset, keskeisten muutosten valmistuminen, hallintatoimet, MFA:n käyttöönotto sekä ajastetut varmistukset. Pyyntömerkintä ei osoita onnistumista. Loki sisältää UTC-ajan, tunnuksen, toiminnon ja joissakin tallennuksissa pyyntönumeron. Se ei sisällä lomakesisältöjä, tunnistuskoodeja tai avaimia. Vain ylläpitäjä saa lukea lokia selaimesta. Loki on samassa tietokannassa eikä ole muutossuojattu. Kaikkia virheitä, kuten ulkoisen tunnistautumisen keskeytyksiä, ei kirjata. Rajaa myös välityspalvelimen lokit, erityisesti callback-osoitteen kyselyosa.

## Kirjautumisen rajat

Paikallinen TOTP on vapaaehtoinen. Käyttöönotto edellyttää voimassa olevaa istuntoa, nykyistä salasanaa ja tunnistussovelluksen koodia. Istuntokohtainen käyttöönotto vanhenee viidessä minuutissa. Avainta säilytetään salatussa kannassa ja sen kopioissa. Palvelin hyväksyy nykyisen tai edellisen 30 sekunnin jakson ja estää saman tai vanhemman jakson käytön onnistuneen vahvistuksen jälkeen. Kellojen täytyy olla synkronissa. TOTP ei suojaa kaikilta tietojenkalastelun muodoilta. Katso [OWASPin MFA-ohje](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html).

Entra-kirjautuminen käyttää yhtä organisaatiota, PKCE S256 -koodinvaihtoa sekä kertakäyttöistä viiden minuutin tilaa, joka sidotaan selaimeen. Palvelin tarkistaa allekirjoituksen, julkaisijan, vastaanottajan, ajan, noncen ja organisaation. Tili on ennakkoon sidottava tenant- ja object-tunnisteisiin. Sähköpostiosoite ei myönnä käyttöoikeuksia. Paikallinen rooli ratkaisee oikeudet. Entra-tunnukselle ei hyväksytä paikallista salasanaa. Organisaatio vastaa Entran MFA-vaatimuksesta. Sovelluksen uloskirjaus päättää paikallisen istunnon. Se ei päätä Microsoftin istuntoa. Pilvessä suljettu tili voi säilyttää aiemman sovellusistuntonsa, joten estä tarvittaessa myös paikallinen käyttöoikeus manage.py disable -komennolla.

## Salaus ja palautus

[SQLCipher](https://www.zetetic.net/sqlcipher/sqlcipher-api/) käyttää satunnaista 32 tavun avainta. Sovellus tarkistaa salauskirjaston ja avaa kannan avaimella ennen tietojen lukemista. Väärä tai kadonnut avain ei käynnistä uuden kannan luontia. Avain on erillinen tiedosto. Oletusasetuksilla se on projektikansiossa, joten koko kansio avaimineen on suojattava. Älä siirrä sitä kokonaisena pilvisynkronointiin. Git-ohitus ei ole pääsynhallintaa.

1. Pysäytä kaikki kirjoittajat. Ota salatusta tietokannasta suojattu kopio ja säilytä avaimen varmuuskopio erillisessä hyväksytyssä avainvarastossa. Avaimen menettäminen voi tehdä aineistosta pysyvästi lukukelvottoman.
2. Testaa palautus erillisessä hakemistossa kopioilla. Anna SUPPORT_DB ja SUPPORT_KEY_FILE ympäristömuuttujina absoluuttisiin polkuihin. Aseta lukuoikeus vain palvelutilille. Testaa `.venv/bin/python manage.py list`, koetunnuksen kirjautuminen ja synteettinen pyyntö.
3. Suojaa vanhat salaamattomat kopiot ja levyn tilannevedokset. Tiedoston korvaus ei takaa aiempien levysisältöjen turvallista hävitystä. Käytä levysalausta.

Isäntäkoneen pääkäyttäjä tai sekä avaimen että tietokannan saanut henkilö voi lukea tietoja. Sovelluksen muistissa tiedot ovat käytön aikana selväkielisinä. Palvelutili on luotettu ylläpitoraja. Salasanan vaihtaminen ei vaihda tietokannan avainta.

Automaattiset SQLCipher-kopiot käyttävät samaa avainta kuin tietokanta. Kopioita ei lähetetä verkkoon. Tiedostojen säilytys ja palautuksen vaikutus tunnuksiin on kuvattu [käyttöohjeessa](KAYTTO-05.md). Valinnainen AWS KMS suojaa avaimen erillisellä salatulla tiedostolla. Avattu avain pysyy palvelinprosessin muistissa. Pääsyn poistaminen KMS:stä ei yksin pysäytä jo käynnissä olevaa prosessia.

## Tietovirrat ja rajat

- **Selain ja paikallinen palvelin.** Lomakkeen ja viestin alkuperäinen teksti kulkee paikalliselle palvelimelle peittoa varten. Säännöt tunnistavat esimerkiksi sähköpostiosoitteita, IPv4-osoitteita, puhelinnumeroita, eräitä nimiä, henkilötunnuksia ja tunnistesanojen jälkeisiä arvoja. Tunnistus voi peittää liikaa tai jättää tietoja näkyviin. Kyseessä ei ole taattu anonymisointi. Vanhoja tietokantarivejä ei muokata automaattisesti.
- **Ollama.** Paikallinen mallipalvelu saa tarvittaessa peitetyn kysymyksen sekä perusohjeita ja hyväksyttyjä lisäohjeita. Keskustelun koko historiaa, tukipyyntörekisteriä ja valmistajan sivun raakatekstiä ei lähetetä mallille. Malli ei voi kutsua työkaluja eikä päättää tallennuksesta.
- **Ulkoinen lähde.** Oletus on pois päältä. Kun SUPPORT_WEB=1, vain ylläpitäjä voi käynnistää HTTPS-haun. Vain kaksi kiinteää support.apple.com-polkua hyväksytään. Palvelin valitsee osoitteen ennalta määritetystä luettelosta, tarkistaa IP-osoitteen julkisuuden ja TLS-varmenteen sekä hylkää uudelleenohjaukset. Pyyntöön ei kopioida istuntotietoja, evästeitä tai käyttäjän tekstiä. Palveluntarjoaja näkee muun muassa lähdeosoitteen, ajankohdan ja valitun artikkelin. Myös DNS-kysely voi näkyä verkon ylläpidolle.
- **Sisällön rajaus.** Yksi verkkohaku kerrallaan, seitsemän sekunnin yhteyskohtainen socket-aikakatkaisu, enintään 1 000 000 tavua HTML:ää ja 3 500 merkin tekstiesikatselu. Aikakatkaisu ei ole koko haun ehdoton aikaraja. Palvelin säilyttää viimeisen esikatselun SHA-256-tiivisteen ja ajankohdan muistissa. Hyväksyntä vaatii tuoreen esikatselun tai ratkaistun pyynnön voimassa olevan version. Tarkista itse lähteen paikkansapitävyys ja tiivistelmä. [OWASP käsittelee epäluotettavan sisällön riskejä](https://genai.owasp.org/llmrisk/llm01-prompt-injection/).
- **Poistaminen.** Ohjekortin poistaminen vaikuttaa uusiin hakuihin. Aiemmat vastaukset, jo käynnissä oleva haku ja varmuuskopiot voivat sisältää ohjetta. Vektorimuisti siivotaan seuraavassa semanttisessa haussa tai prosessin päättyessä. Tietokannan rivin poistaminen ei takaa fyysistä ylikirjoitusta.

Kaikki tehtävät toimivat saman Python-prosessin oikeuksilla. Moduulirajat eivät eristä käyttöjärjestelmätasolla. Työpaikkakokeilussa pidä verkkohaku pois päältä, ellei sille ole hyväksyntää. Ennen tuotantoa sijoita noutaja erilliseen ympäristöön ilman pääsyä tietokantaan ja rajaa ulosmenevät yhteydet myös verkkotasolla.

## Labin luottamusraja

[Valinnainen prosessi](INTEGRAATIOT.md#alertmanager) kuuntelee vain osoitteessa 127.0.0.1:18765. POST /alerts hyväksyy enintään 16 KiB JSONia ja erillisen 256-bittisen Bearer-tunnuksen. Kiinteä lähde, vakavuus ja kuvaus estävät vapaiden kenttien siirtymisen tukipyyntöön. Tunnus ei anna luku-, ratkaisu- tai komentooikeutta. Prosessi itse tarvitsee kirjoitusoikeuden kantaan.

HTTP kulkee Docker Desktopin kautta salaamattomana. Labin paikallinen Alertmanager-rajapinta sallii myös paikalliset syötteet. Tunnus todentaa välittäjän, ei häiriön aitoutta. Epäluotettava paikallinen ohjelma voisi aiheuttaa vääriä pyyntöjä. Älä käytä jaetulla koneella, julkaise portteja verkkoon tai avaa tunnelia. Säilytä tunnus yksityisenä (0600). Vaihda se pysäyttämällä molemmat prosessit, siirtämällä vanha avain pois käytöstä ja alustamalla uusi. Älä käytä tietokannan avainta webhookissa.
