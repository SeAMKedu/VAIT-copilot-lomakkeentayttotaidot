---
name: ratkaise-palvelukuvauksen-tiedot
description: Ratkaisee jokaisen nykyisen palvelukuvauksen vastauksen ja tehtäväkohtaisen vastuun lähdenäytöstä sekä tarkistaa esitäytöt ja puuttuvat tiedot.
---

# Ratkaise kaikki vastaukset

Versio v4. Lue [tietosopimus](references/workflow-contract.md) ja
[lähdesäännöt](references/lahde-ja-paattelysaannot.md).

Syöte: fieldmap.json, sources.json ja inventory.json.
Tuotos: worklist.json ja tarvittaessa täydennetyt lähdeotteet.

Luo jokainen answers.id työlistaan täsmälleen kerran.
Päätä arvo tai yksilöity puuttumisen/ristiriidan/esteen syy.

Tarkista vastaavuus: kysymyksen merkitys, tehtävä, oikea osapuoli,
määrä/yksikkö, ajanjakso sekä ehdot ja rajaukset. Liitä täsmällinen lähdeote.
Pelkkä sama sana ei osoita merkitysvastaavuutta.

Ratkaise palvelun yksityiskohdat ennen sen vastuunjakoa.
Käsittele tehtävät erikseen. Asiatarkastus, hyväksyntä, tiliöinti,
seurantakohteet ja maksatus eivät peri vastuuta toisiltaan.
Nämä ovat päättelyn esimerkkejä, eivät pakollinen lomakemalli.

Tarkista myös esitäytöt ja esimerkkirastit. Keep tarvitsee saman
lähdenäytön kuin uusi vastaus. Vanha Asiakas/Priima ei ole todiste.
Lähteetön esitäyttö neutraloidaan turvallisesti tai kirjataan blocked-tilaan.

Valitse vain kentän todellinen vaihtoehto. Jos lähteen vastausta ei ole
valikossa, kirjaa tekninen este. Älä lisää vaihtoehtoa, tasoita kenttää
tekstiksi tai kirjoita toiseen tekstikenttään varsinaisen valinnan sijasta.

Vastaa tiedolla kaikkiin sitä kysyviin kohtiin. Yleinen järjestelmäkuvaus
ei korvaa tehtäväkohtaisia vastauksia esimerkiksi henkilömuutoksista,
palkkatapahtumista tai vuosilomista, jos lomake kysyy niitä erikseen.

Vapaaseen vastausalueeseen vain lyhyt, lähteeseen perustuva vastaus.
Puutehuomautukset, lähdeviitteet ja päättelyn perustelut eivät kuulu Wordiin.
Älä korvaa vakioehtoa tai palvelulupausta uudella yhteenvedolla.

Kirjaa decision, mode, action, value, evidence ja reason tietosopimuksen mukaan.
Puuttuva tieto ei ole false-valintaruutuvastaus. Not_applicable vaatii näytön.
Sovittu tehtävä ei todista tehtävän tai kontrollin suorittamista.
