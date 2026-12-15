# IT Support Assistant

Suomenkielinen työkalu lähituen ensiarvioon. Käyttäjä voi etsiä ohjeen, kirjata ongelman vaikutuksen ja täydentää tukipyyntöä myöhemmin. Sovellus toimii yhdellä koneella Pythonin standardikirjastolla. Paikallinen Ollama täydentää hakua.

**Käyttöraja** · Yhden käyttäjän työnäyte kuvitteelliselle aineistolle. Tietokanta on salaamaton. Älä syötä henkilötietoja, salasanoja tai yrityksen aineistoa. Lue [tietoturva ja palvelinkokeilun rajat](SECURITY.md).

## Kokeile kahdessa minuutissa

Käytä Pythonia 3.12 tai uudempaa. Aja projektikansiossa macOS:llä tai Linuxilla seuraava komento.

```sh
python3.12 app.py
```

Jos Python 3.12 on asennettu uv:n kautta, käytä komentoa `uv run --offline --no-project --python 3.12 python app.py`. Avaa [paikallinen työtila](http://127.0.0.1:8765/). Syötä projektikansioon syntyneen `access.key`-tiedoston sisältö. Macilla voit kopioida sen toisessa pääteikkunassa samasta kansiosta komennolla `pbcopy < access.key`. Tyhjennä leikepöytä käytön jälkeen. Avain vaihtuu käynnistyksessä. Ctrl+C pysäyttää palvelun.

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

- **Nopea haku.** 18 ohjetta kattavat muun muassa laitteita, VPN:n, verkkoyhteydet, sähköpostin ja tietojenkalastelun. Tunnistetut ilmaukset toimivat ilman Ollamaa. Muutamat jatkovastaukset hyödyntävät kahdeksan viimeisen käyttäjäviestin avainsanaosumia.
- **Semanttinen haku.** Käynnistä halutessasi paikallinen Ollama osoitteessa 127.0.0.1 portissa 11434. Tarkista komennolla `ollama list`, että mallit `qwen3-embedding:0.6b` ja `qwen2.5:3b` ovat asennettuina. Sovellus ei lataa malleja verkosta.
- **Muistinkäyttö.** Ohjevektorit jäävät prosessin muistiin. Mallit ajetaan peräkkäin ja niitä pyydetään vapauttamaan muisti heti. Ensihaku voi kestää kymmeniä sekunteja. Avainsanahaku ja lomake toimivat myös mallin ollessa varattu.
- **Tietovirta.** Mallille välitetään tarvittaessa nykyinen kysymys ja ohjeaineisto. Tallennettuja pyyntöjä ei käytetä hakuaineistona. Keskustelua ei tallenneta tietokantaan. Ensimmäinen viesti kopioidaan muokattavaksi ongelmakuvaukseksi.

## Ylläpito ja testaaminen

```sh
python3.12 -m unittest -v
python3.12 evaluate.py
python3.12 support.py
```

Ensimmäinen komento ajaa automaattitestit ilman malleja. Toinen käyttää oikeaa paikallista Ollamaa ja muistitietokantaa. Kolmas avaa alkuperäisen komentorivityökalun. [Testitulokset ja rajoitteet](TESTAUS.md).

Tietokanta `support.db` luodaan projektikansioon. Kopioi se talteen palvelimen ja komentorivityökalun ollessa pysäytettyinä ennen päivitystä. Käynnistys lisää aiempiin tukipyyntöihin versionumeron. Kolme alkuperäistä ohjetta ovat tiedostossa [support.py](support.py). Lisää uudet ohjeet [knowledge.py](knowledge.py)-listan loppuun, jotta tunnisteet säilyvät. Alustus lisää vain puuttuvat tunnisteet. Olemassa olevien ohjeiden päivitys edellyttää erillistä tietokantamuutosta.

Kehityksessä on käytetty Codexia koodin, testien ja dokumentaation laatimiseen.
