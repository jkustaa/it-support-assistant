# Versio 1.4.0 · asennus ja päivitys

## Henkilökohtainen kokeilu

Aja komennot projektikansiossa. Asenna ensin [uv](https://docs.astral.sh/uv/). Ensimmäinen käynnistys tarvitsee verkkoyhteyden Pythonia ja riippuvuuksia varten. Käytä kuvitteellisia tietoja.

```sh
./start.sh
```

Valitse ensimmäisellä kerralla admin-tunnuksen salasana. Avaa http://127.0.0.1:8765/. Pysäytä palvelin Ctrl+C:llä. Kielivalinta on kirjautumissivulla. Pikakäynnistys käyttää paikallisia oletuspolkuja ja synkronoi .venv-ympäristön. Käytä palvelimella [palvelinohjetta](PALVELIN.md).

**Päivitys versiosta 1.3.0.** Ota ennen päivitystä kopio komennolla `.venv/bin/python manage.py backup`. Varmista, että tietokannan avain on saatavilla erillistä palautusta varten. Pysäytä palvelu, päivitä lähdekoodi ja käynnistä samasta kansiosta. Älä alusta olemassa olevaa kantaa uudelleen tai luo uusia allekirjoitusavaimia. Ohjepakettien Ed25519-avainten ja allekirjoitusten muoto säilyi.

## Valinnainen paikallinen mallihaku

Tarkista komennolla `ollama list`, että koneella on qwen3-embedding:0.6b ja qwen2.5:3b. Sovellus ei lataa niitä automaattisesti. Valitse yksi käynnistystapa kerrallaan.

| Komento | Vaikutus |
| --- | --- |
| `./start.sh` | Kevyt haku ilman malleja oletusasetuksilla |
| `SUPPORT_KEYWORD_ONLY=0 ./start.sh` | Ollama voi arvioida sanahaun jälkeen epäselväksi jääneen kysymyksen |
| `SUPPORT_KEYWORD_ONLY=0 SUPPORT_PRECOMPUTE=1 ./start.sh` | Laskee 24 julkisen ohjeen vektorit käynnistyksen yhteydessä taustalla |
| `SUPPORT_STRANDS=1 ./start.sh` | Strands ohjaa paikallista malliketjua tuetuissa ympäristöissä |

Esilaskenta käyttää prosessin muistia. Indeksi häviää palvelun pysähtyessä. Sanahaku toimii myös esilaskennan aikana. Mallihakua vaativa kysymys voi saada varattu-ilmoituksen. Palauta kevyt tila pysäyttämällä palvelin ja ajamalla `SUPPORT_KEYWORD_ONLY=1 SUPPORT_STRANDS=0 ./start.sh`.

## Intel-Mac ja lisäosat

Intel-Macin sanahaku, allekirjoitetut ohjepaketit ja suora Ollama-haku toimivat ilman Strandsia. Lukitun cryptography 50.0.2 -version valmista Python 3.12 -asennuspakettia ei löytynyt tälle Macille. MCP, Strands ja Entra tarvitsevat sen suoraan tai välillisesti. Pikakäynnistys ei käännä paketteja lähdekoodista. Älä palauta haavoittuvaksi ilmoitettua vanhaa versiota.

- **MCP**. Käytä [verkotonta MCP-konttia](INTEGRAATIOT.md#docker-compose).
- **Entra**. Käytä [Linux-palvelimen ohjetta](PALVELIN.md) ja erillistä testiympäristöä.
- **Strands**. Käytä alla olevaa Compose-vaihtoehtoa. Docker käyttää omia nimettyjä taltioita. Paikallinen support.db ja sen käyttäjät eivät siirry konttiin. Pysäytä muu porttia 8765 käyttävä palvelu. Aja init vain uuden Compose-asennuksen ensimmäisellä käyttökerralla.

```sh
docker compose -f compose.yaml -f compose.strands.yaml build desk
docker compose -f compose.yaml -f compose.strands.yaml run --rm desk python manage.py init
docker compose -f compose.yaml -f compose.strands.yaml up -d desk
```

Ollama ei sisälly kuvaan. Yhteys edellyttää, että Docker Desktopin host.docker.internal tavoittaa isäntäkoneen Ollaman. Älä avaa porttia 11434 lähiverkkoon. Jos yhteys ei onnistu, käytä suoraa paikallista Ollama-hakua. Pysäytä kontti komennolla `docker compose -f compose.yaml -f compose.strands.yaml down`. Säilytä tietokanta- ja avaintaltiot. [Varmuuskopiot ja tavallinen Docker-asennus](KAYTTO-05.md).
