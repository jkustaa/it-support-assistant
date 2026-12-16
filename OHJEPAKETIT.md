# Oma ohjepankki

**Yhden organisaation käyttöön riittää paikallinen tuonti.** Jätä verkkotuonti ja vienti pois käytöstä. Kaikki hyväksytyt ohjeet voivat näkyä jokaiselle kirjautuneelle chatissa. Lomakkeen kirjoitusehdotukset käyttävät vain mukana toimitettuja yleisohjeita. Eri asiakkaille tai salassapitoryhmille tarvitaan erilliset asennukset.

## Oman dokumentaation tuonti

1. Käynnistä asennus ensin kerran. Varaa palvelutilin ja tietokanta-avaimen käyttö vain luotetulle ylläpidolle. Paikallinen komento käyttää palvelutilin oikeuksia suoraan.
2. Kopioi [malli](esimerkkiohjeet.md) projektin ulkopuolelle. Tiivistä jokainen ratkaisu käyttäjälle sopivaksi. Poista tunnukset, henkilötiedot, sisäiset osoitteet ja salaisuudet. Tarkista myös toimenpiteiden turvallisuus.
3. Aja projektikansiossa omalla tiedostopolullasi seuraavat komennot.

```sh
.venv/bin/python manage.py backup
.venv/bin/python manage.py import-guides "$HOME/ohjeet.md"
```

Lue esikatselu yksityisessä päätteessä. Vahvista kirjoittamalla **HYVÄKSY** tai peru Enterillä. Kokeile chatissa ohjeen yksilöllistä hakusanaa. Poista virheellinen ohje käytöstä ylläpitonäkymässä.

UTF-8-muotoinen .md tai .txt saa sisältää 1–20 ohjetta. Sekä tiedoston että tarkistetun ohjelistan kokoraja on 48 000 tavua. Aloita jokainen ohje rivillä `# Otsikko` (enintään 100 merkkiä). Kirjoita seuraavalle riville `Hakusanat:` ja välilyönnein erotetut hakusanat (enintään 120 merkkiä). Lisää alle ratkaisu (enintään 600 merkkiä). Paikallinen tuonti antaa 180 päivän voimassaolon. Päällekkäinen otsikko keskeyttää koko tuonnin. Tietokantatiedostoja, Word- tai PDF-liitteitä ei tueta.

## Siirto kahden luotetun asennuksen välillä

Molemmissa tarvitaan `uv sync --locked --extra sharing` tai paikallinen `./start.sh`. Dockerin oletuskuvasta lisäosa puuttuu. Käytä vain paikallista silmukkaosoitetta tai organisaation HTTPS-palvelua. Asetukset luetaan palvelinympäristöstä. Käynnistä palvelu uudelleen muutosten jälkeen.

1. **Lähettävän palvelimen ylläpitäjä** ajaa `.venv/bin/python manage.py signing-key`. Toimita tulostettu julkinen avain vastaanottajalle. Suojaa yksityinen `.private/guide-signing.key` palvelutilille. Salli vienti asetuksella `SUPPORT_EXPORT_GUIDES=1` vain tarvittaessa.
2. **Vastaanottavan palvelimen ylläpitäjä** tarkistaa koko julkisen avaimen ennestään tunnetun yhteyshenkilön kanssa erillisessä kanavassa. Aseta `SUPPORT_TRUSTED_SIGNERS` arvoksi tarkistettu heksadesimaaliavain. Erota useat avaimet pilkuin. Älä hyväksy avainta pelkän pakettilähetyksen perusteella.
3. **Lähettävän sovelluksen ylläpitäjä** valitsee hyväksytyt voimassa olevat ohjeet ja tallentaa .itkb-tiedoston. Käytä erillistä satunnaista vähintään 16 merkin salasanaa ja toimita se eri kanavalla. Paketti sisältää ohjeista vain otsikon, hakusanat, ratkaisun ja voimassaolopäivän. Tarkista vapaa teksti käsin.
4. **Vastaanottavan sovelluksen ylläpitäjä** avaa paketin salasanalla, lukee ohjeet ja vahvistaa vain sopivat kohdat kymmenessä minuutissa. Allekirjoitus osoittaa avaimen käytön. Myös luotettu lähettäjä voi lähettää virheellisen ohjeen.
5. Sulje siirrot poistamalla asetukset ja käynnistämällä palvelut uudelleen. Jos avain vaarantuu, poista luottamus heti ja tarkista aiemmin tuodut ohjeet erikseen. Luottamuksen poisto ei peru hyväksyttyjä ohjeita eikä hävitä tiedostokopioita.
