# Työpaikan Linux-palvelin ja AWS-kokeilu

Nämä ovat käyttöönoton esimerkkejä. Testattu ympäristö on macOS, ei Linux, Caddy tai AWS. Käytä ensin vain kuvitteellista aineistoa. Tarvitset organisaation hyväksymän palvelimen ja ylläpito-oikeudet. Sovellus käyttää yhtä Waitress-prosessia ja paikallista SQLCipher-kantaa. Istunnot ja yritysrajat elävät prosessin muistissa. Älä jaa kantaa verkkolevyllä tai aja useita palvelinprosesseja.

## 1. Valmistele yksi Linux-kone

Asenna Python 3.12 ja uv. Käytä organisaation hallitsemaa palvelutiliä `itsupport`, jolla ei ole interaktiivista kirjautumista. Asenna tarkistettu julkaisu hakemistoon `/opt/it-support`. Koodin ja virtuaaliympäristön tulee olla palvelutilille vain luettavia. Käytä järjestelmään asennettua Pythonia, sillä palvelu ei näe kotihakemistoja.

```sh
cd /opt/it-support
uv sync --locked --python /usr/bin/python3.12 --no-build
sudo install -d -o itsupport -g itsupport -m 0700 /var/lib/it-support /etc/it-support
sudo -u itsupport env SUPPORT_DB=/var/lib/it-support/support.db \
  SUPPORT_KEY_FILE=/etc/it-support/database.key \
  /opt/it-support/.venv/bin/python manage.py init
sudo chown root:itsupport /etc/it-support
sudo chmod 0750 /etc/it-support
```

Alusta vain uusi tietokanta. Käytä vanhalle salaamattomalle kannalle [muunnosohjetta](README.md) ja jo salatulle kannalle erikseen palautettua avainta. Suojaa avain oikeuksin 0600 tai 0400 ja omistajaksi itsupport. Palvelun käynnistyttyä tarkista, ettei avain ole varmuuskopioissa kannan rinnalla. Sama levykuva voi sisältää molemmat tiedostot. Käytä tuotantoratkaisussa erillistä organisaation avainpalvelua.

Aja myös manage.py create, reset, disable, list ja events samoilla ympäristömuuttujilla ja samalla palvelutilillä. Palvelun ympäristömuuttujat eivät automaattisesti siirry ylläpitäjän päätteeseen.

## 2. Valitse yhteystapa

**Yhden ylläpitäjän kokeilu.** Jätä SUPPORT_ORIGIN asettamatta. Käytä SSH-tunnelia tai alla kuvattua Session Manager -yhteyttä. Paikallinen portti 8765 on oltava vapaa.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:8765 kayttaja@palvelin
```

**Työryhmän sisäinen HTTPS.** Aseta tiedostoon /etc/it-support/origin.conf yksi rivi `SUPPORT_ORIGIN=https://support.example.internal`. Vaihda nimi sekä tähän että [Caddyn esimerkkiin](deploy/Caddyfile). Käytä omaa DNS-nimeä ja organisaation luottamaa TLS-varmennetta. Aseta välityspalvelin samalle koneelle, välitä alkuperäinen Host ja rajaa portti 443 vain hyväksyttyyn verkkoon. Älä julkaise sovellusporttia tai Ollamaa. Varmista välityspalvelimen lokien tietosuoja ja käyttörajoitukset. Tarkista asetukset ennen käynnistystä komennolla `caddy validate --config /etc/caddy/Caddyfile`.

## 3. Käynnistä ja tarkista

```sh
sudo install -m 0644 deploy/it-support.service /etc/systemd/system/it-support.service
sudo systemd-analyze verify /etc/systemd/system/it-support.service
sudo systemctl daemon-reload
sudo systemctl enable --now it-support.service
sudo systemctl status it-support.service
```

[Palveluyksikkö](deploy/it-support.service) rajaa kirjoittamisen tilahakemistoon ja yksityisiin tilapäistiedostoihin. Verkkoliikenne on tarkoitettu vain loopback-osoitteisiin. Varmista systemd:n ja käyttöjärjestelmän IP-rajausten tuki ja käytä lisäksi palomuuria. Verkkotuonti on tässä mallissa pois käytöstä. Ollama on valinnainen ja sijaitsee samalla koneella. Älä käytä tässä kokoonpanossa SUPPORT_WEB=1-asetusta.

Tarkista käynnistyksen jälkeen käyttäjäkohtainen kirjautuminen, kahden testikäyttäjän tietojen erillisyys, tukihenkilön pääsy, uloskirjaus ja palautus erillisestä varmuuskopiosta. HTTPS-tilassa tarkista myös varmenne ja Secure-eväste. Pysäytä palvelu päivityksen ja tiedostovarmistuksen ajaksi.

## 4. AWS-vaihtoehto

Yksi yksityinen EC2-instanssi voi käyttää samaa rakennetta. Tässä esimerkissä ei tarvita sovellukselle julkista IP-osoitetta eikä sisäänpäin avointa 8765-porttia. Varaa kustannukset, alue ja käsittelyluvat ennen ympäristön perustamista. Malliajojen nopeus ja muistinkulutus on mitattava valitulla koneella.

1. Käytä organisaation hyväksymää käyttöjärjestelmäkuvaa, salattua EBS-levyä, rajattua IAM-roolia ja hallittua SSM Agentia. Järjestä hallintayhteyksien tarvitsemat HTTPS-yhteydet tai VPC-päätepisteet. Katso [AWS:n edellytykset](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-prerequisites.html).
2. Asenna sovellus kuten yllä. Rajaa Session Manager vain valtuutetuille ylläpitäjille. Porttiohjaus on ylläpitoyhteys, ei yleinen käyttäjäkirjautuminen.
3. Käytä paikallista AWS CLI:tä ja Session Manager -lisäosaa. Vaihda kohdetunniste ja käytä oikeaa aluetta. Pidä yhteys auki kokeilun ajan.

```sh
aws ssm start-session --target i-EXAMPLE \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["8765"],"localPortNumber":["8765"]}'
```

Avaa http://127.0.0.1:8765/ ja kirjaudu sovelluksen omalla tunnuksella. Sulje tunneli lopuksi. [AWS:n porttiohjausohje](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html)

## 5. Valinnaiset integraatiot

Paikallinen käyttö ei edellytä kumpaakaan integraatiota. Julkaisun oletuskontti sisältää vain perusriippuvuudet. Käytä tässä luvussa Python-asennusta. Asenna valintasi mukaan `uv sync --locked --no-build --extra entra`, `uv sync --locked --no-build --extra kms` tai molemmat valitsimet samassa komennossa. Käytä samoja valitsimia päivityksissä. Pelkkä uv sync voi poistaa lisäosat.

Oletuspalveluyksikkö sallii vain paikallisliikenteen. Molemmat integraatiot tarvitsevat erikseen hyväksytyn ulospääsyn, nimipalvelun ja TLS-varmenteiden tarkistuksen. Sovita systemd:n verkkoasetukset hallittuun verkkoon ja rajaa yhteydet palomuurilla tai palvelupäätepisteillä. Älä avaa julkista sisäänpääsyä sovellukseen. Käytä vain organisaation luvalla. Palveluista voi aiheutua kuluja.

### Microsoft Entra ID

1. Rekisteröi yhden organisaation Web-sovellus. Määritä paluuosoitteeksi täsmälleen `https://support.example.internal/entra/callback` omalla HTTPS-nimelläsi. Käytössä ovat openid ja profile. Pidä organisaation MFA-käytäntö voimassa.
2. Anna seuraavat asetukset palvelinprosessille. Käytä asiakassalaisuuden **arvoa** yksityisessä 0600-tiedostossa. Älä tallenna arvoa Git-repositorioon tai komentoriville.

```ini
SUPPORT_ORIGIN=https://support.example.internal
SUPPORT_ENTRA_TENANT=<organisaation UUID>
SUPPORT_ENTRA_CLIENT=<sovelluksen UUID>
SUPPORT_ENTRA_SECRET_FILE=/etc/it-support/entra.secret
```

3. Luo uusi paikallinen roolisidos palvelutilillä. Käytä kohdeorganisaation käyttäjän Object ID:tä ja valitse pienin tarvittava rooli. Anna tietokantapolut kuten luvussa 1.

```sh
.venv/bin/python manage.py entra tukija-sso support TENANT_UUID OBJECT_UUID
```

4. Käynnistä palvelu uudelleen. Valitse **Kirjaudu Microsoft-tilillä**. Varmista erillisillä koetunnuksilla, että vain sidotut, aktiiviset tilit saavat oman roolinsa oikeudet. Käyttöön jää myös erillinen paikallinen kirjautuminen. Hallitse paikalliset ylläpitotunnukset organisaation ohjeen mukaan.

Tekninen tausta on kuvattu Microsoftin [valtuutuskoodin vaihdossa](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow) ja [ID-tunnisteen kentissä](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference).

### AWS KMS

Toteutus suojaa olemassa olevan SQLCipher-avaimen. Sovellus ei luo AWS-avaimia tai instansseja. AWS saa avaimen käärimistä varten 32 tavun avainmateriaalin ja salausta yksilöivän kontekstin. Tietokannan sisältö ja varmuuskopiot eivät siirry KMS:ään.

1. Alusta ensin paikallinen salattu kanta. Pysäytä palvelu ja varmista palautus. Valitse hyväksytty symmetrinen AWS KMS -avain ja täysi avaimen ARN. Käytä väliaikaisia roolitunnuksia. Rajaa alustusroolin kms:Encrypt ja kms:Decrypt vain tähän avaimeen. Ajossa tarvitaan vain kms:Decrypt. Salauskontekstin kentät ovat application=it-support-assistant ja purpose=sqlcipher-v1.
2. Aja luotetussa ympäristössä, jossa SUPPORT_KEY_FILE osoittaa alkuperäiseen avaimeen. Valitse uusi kohdetiedosto, johon alustusroolilla on kirjoitusoikeus. Komento tarkistaa purkamisen ennen tallennusta.

```sh
.venv/bin/python manage.py wrap-key "$KEY_ARN" /suojattu/desk.kms
```

3. Anna palvelulle ja palautuskomentoihin SUPPORT_KMS_ARN samalla avaimen ARN-arvolla ja SUPPORT_KMS_BLOB salatun tiedoston absoluuttisella polulla. Rajaa tiedoston oikeudet palvelutilille. Käynnistä palvelin ja tarkista kirjautuminen sekä palautus. Vasta onnistuneen tarkistuksen jälkeen siirrä paikallinen avain erilliseen suojattuun palautusvarastoon.
4. Jos vain toinen KMS-asetus on annettu tai purkaminen epäonnistuu, palvelu ei käytä paikallista varavaihtoehtoa. Purku tehdään kerran prosessissa ja avain säilyy muistissa. Myös erilliset hallintakomennot voivat tehdä maksullisen KMS-kutsun. Tarkista käyttöoikeudet, verkkoyhteys ja avaimen saatavuus myös palautusharjoituksessa.

Katso [AWS KMS Decrypt](https://docs.aws.amazon.com/kms/latest/APIReference/API_Decrypt.html). Ennen tuotantoa tarvitaan organisaation hyväksyntä, riippumaton tarkistus, avainten kiertosuunnitelma, valvonta ja erillinen palautusharjoitus.
