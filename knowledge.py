"""Synthetic first-line support articles. No organization-specific data."""

EXTRA = [
    (
        "Langaton verkko ei yhdisty",
        "wifi wlan langaton lähiverkko",
        "Tarkista, että Wi-Fi on päällä ja lentotila pois päältä. Valitse organisaation hyväksymä verkko. Näkyykö verkko samalla alueella muille käyttäjille?",
    ),
    (
        "VPN-yhteys katkeaa",
        "vpn etäyhteys etäyhteyttä",
        "Tarkista ensin, toimiiko internetyhteys. Yritä muodostaa yhteys uudelleen työpaikan VPN-sovelluksella. Jos näet varmennevaroituksen, keskeytä ja ota yhteys tukeen.",
    ),
    (
        "Sähköposti ei päivity",
        "sähköposti sähköpostit outlook sähköpostia",
        "Tarkista verkkoyhteys ja sähköpostisovelluksen yhteystila. Vertaa tilannetta työpaikan selainpostiin. Näkyvätkö uudet viestit siellä?",
    ),
    (
        "Kamera ei näytä kuvaa",
        "kamera kamerani webkamera videokuva",
        "Tarkista kameran suojaluukku ja kokoussovelluksen kameravalinta. Sulje muut kameraa käyttävät sovellukset ja kokeile esikatselua.",
    ),
    (
        "Kuulokkeista ei kuulu ääntä",
        "kuulokkeet kuulokkeista kaiuttimet kaiuttimista äänentoisto",
        "Valitse oikea äänilaite sekä järjestelmässä että kokoussovelluksessa. Tarkista mykistys ja kokeile testiääntä pienellä voimakkuudella.",
    ),
    (
        "Tietokone toimii hitaasti",
        "hidas hidastelee jumittaa hidastuu",
        "Tallenna keskeneräiset työt. Sulje tarpeettomat sovellukset ja käynnistä kone uudelleen. Kirjaa, hidastuuko koko kone vai vain yksi sovellus.",
    ),
    (
        "Levytila loppuu",
        "levytila levytilaa tallennustila tallennustilaa",
        "Tarkista tallennustilan käyttö järjestelmän asetuksista. Kirjaa jäljellä oleva tila. Pyydä tuelta apua ennen työaineiston poistamista tai siirtämistä.",
    ),
    (
        "Kirjautuminen epäonnistuu",
        "kirjautuminen kirjauduttua salasana käyttäjätili lukittu",
        "Tarkista näppäimistön kieli ja vaihtolukko. Jos tili on lukittu, lopeta kirjautumisyritykset ja käytä työpaikan virallista palautuskanavaa. Älä jaa salasanaa.",
    ),
    (
        "Monivaiheisen tunnistautumisen ongelma",
        "mfa authenticator tunnistautuminen vahvistuspyyntö",
        "Hyväksy vain itse aloittamasi kirjautuminen. Hylkää odottamaton pyyntö ja ilmoita siitä heti työpaikan tietoturvatiimille virallista kanavaa pitkin. Älä jaa koodeja.",
    ),
    (
        "Epäilyttävä viesti",
        "kalastelu tietojenkalastelu phishing huijausviesti epäilyttävä",
        "Älä avaa linkkejä tai liitteitä. Ilmoita viestistä heti työpaikan virallisen ilmoituskanavan kautta. Jos avasit linkin tai annoit tietoja, ota heti yhteys tietoturvatiimiin.",
    ),
    (
        "Jaettuun kansioon ei pääse",
        "verkkolevy verkkolevylle käyttöoikeus käyttöoikeudet kansioon",
        "Tarkista työverkon yhteys ja käytössä oleva työtili. Jos käyttö estyy edelleen, pyydä kansion omistajaa tarkistamaan oikeutesi.",
    ),
    (
        "Tiedostot eivät synkronoidu",
        "onedrive synkronointi synkronoidu",
        "Tarkista synkronointisovelluksen tila ja vapaa levytila. Kirjaa virhekoodi. Säilytä paikalliset muutokset äläkä poista synkronoimattomia tiedostoja.",
    ),
    (
        "Selain ei avaa sivua",
        "selain selaimessa nettisivu verkkosivu",
        "Tarkista osoite ja kokeile toista tuttua sivua. Jos saat varmennevaroituksen, älä ohita sitä. Kirjaa virhekoodi ilman osoitteen yksityisiä tietoja.",
    ),
    (
        "Hiiri ei reagoi",
        "hiiri hiiren osoitin",
        "Tarkista hiiren virta ja akun varaustaso. Kokeile langallisen hiiren liittämistä suoraan tietokoneeseen telakan sijaan.",
    ),
    (
        "Näppäimistö kirjoittaa vääriä merkkejä",
        "näppäimistö näppäimistön näppäimet",
        "Tarkista aktiivinen näppäimistöasettelu sekä numero- ja vaihtolukko. Kokeile kirjoittaa tavallista tekstiä tyhjään asiakirjaan.",
    ),
]

EXTRA.extend(
    [
        (
            "Teams-kokoukseen liittyminen ei onnistu",
            "teams teamskokous",
            "Avaa kokous omasta Teams-kalenteristasi. Tarkista, että käytät kutsun saanutta työtiliä. Jos odotat aulassa, pyydä järjestäjää tarkistamaan osallistumisoikeus. Kerro tuelle virheilmoitus ilman kokouslinkkiä.",
        ),
        (
            "Microsoft 365 -sovelluksen aktivointi",
            "office aktivointi aktivointivirhe lisenssi microsoft365 m365",
            "Tarkista Office-sovelluksen tilitiedoista, että käytät työtiliä. Jos lisenssiä ei löydy, kerro tuelle sovelluksen nimi ja virheilmoitus. Älä lähetä tuoteavainta.",
        ),
        (
            "Windowsin päivitys ei valmistu",
            "windowsupdate windows-päivitys",
            "Tallenna työsi ja kytke laite virtalähteeseen. Tarkista Windows Updaten tila asetuksista. Jos järjestelmä pyytää uudelleenkäynnistystä, noudata työpaikan ohjetta. Ilmoita tuelle virhekoodi. Älä katkaise virtaa asennuksen aikana.",
        ),
        (
            "Microsoft Entra estää pääsyn",
            "entra aadsts53003 conditionalaccess",
            "Tarkista, että olet valinnut oikean työtilin. Kirjaa sovellus, kellonaika ja virhekoodi. Pyydä IT-tukea tarkistamaan kirjautumistapahtuma ja käyttöehdot. Älä yritä ohittaa organisaation suojauskäytäntöä.",
        ),
        (
            "Intune ja laitteen vaatimustenmukaisuus",
            "intune yritysportaali vaatimustenmukaisuus",
            "Tarkista verkkoyhteys. Valitse oma laite Yritysportaalissa ja tarkista sen tila. Noudata vain organisaation hyväksymiä ohjeita. Jos tila ei päivity, kerro tuelle ilmoituksen teksti. Älä poista työpaikan laitehallintaa.",
        ),
        (
            "SharePoint-sivuston käyttöoikeus",
            "sharepoint",
            "Tarkista, että olet kirjautunut oikeaan organisaatioon. Avaa sivusto tutusta työpaikan aloitusnäkymästä. Jos käyttö estyy, pyydä sivuston omistajaa tarkistamaan oikeutesi. Älä tee tiedostosta julkista.",
        ),
    ]
)
