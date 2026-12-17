# Arkkitehtuuripäätökset 1.6.0

## 001 · Sanahaku ensin

Pienen muistin ja hitaan prosessorin vuoksi oletushaku käyttää esikäsiteltyä suomenkielistä sanastoa. Vapaa mallivastaus voisi lisätä ohjeeseen tarkistamattomia vaiheita. Valinnainen Ollama arvioi ohjeen soveltuvuutta. Käyttäjä saa hyväksytyn ohjeen tai mahdollisuuden jatkaa tukipyyntöön. Varovaisuus jättää osan kysymyksistä ilman osumaa. [Testitulokset](TESTAUS.md).

## 002 · Ohjevektorit prosessin muistissa

Kysymysten pysyvä välimuisti voisi sisältää luottamuksellisia tietoja ja palauttaa vanhaa sisältöä. Esilaskenta kattaa julkiset ohjeet ja käyttää samaa lukkoa kuin mallihaku. Uudelleenkäynnistys vaatii uuden laskennan. Käyttäjän kysymyksiä ei lisätä pysyvään hakuindeksiin.

## 003 · Allekirjoituksen yhteensopivuus

Intel-Macin kevyt asennus käyttää [PyNaCl-kirjastoa](https://pynacl.readthedocs.io/en/latest/signing/). Ed25519-avaimet ja allekirjoitettava sisältö säilyvät ennallaan. Tarkistamme yhteensopivuuden molempiin suuntiin Linuxissa. Lisäosien riippuvuuksia varten tarjoamme erilliset [käyttöönotto-ohjeet](KAYTTO-14.md).

## 004 · Julkinen integraatioraja

REST ja MCP lukevat erillistä julkista ohjekokoelmaa. Ne eivät tarvitse tukipyyntökannan avainta. Jira- ja ServiceNow-esikatselut tuottavat paikallisen esimerkin. Todellinen lähetys vaatisi erillisen päätöksen tietosisällöstä, valtuutuksesta ja lokituksesta.

## 005 · Julkaisun tarkistukset

Lukitsemme testiaineiston tiivisteellä ja mittaamme myös vääriä ohjeita. Pelkkä vastausten määrä palkitsisi arvailua. Riippuvuustarkistukset ajetaan myös ajastetusti, koska ilmoituksia voi tulla julkaisun jälkeen. Synteettisen testin läpäisy ei osoita toimivuutta työpaikan omalla sanastolla.

## Erillinen hälytysvastaanotin

Pidämme ohjehaun ja hälytysten kirjoitusoikeudet erillään. Yksi kiinteä lähde mahdollistaa atomisen toistojen tunnistuksen ilman uutta viestijonoa. Hintana on rajallinen uudelleentoimitus pitkissä katkoissa. [Rajaukset](SECURITY.md#labin-luottamusraja).
