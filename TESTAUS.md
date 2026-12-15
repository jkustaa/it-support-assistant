# Testaus 15.12.2026

Intel MacBook Air, 8 Gt RAM, macOS ja Python 3.12. Vain kuvitteellista aineistoa.

## Toistettavat tarkistukset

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
