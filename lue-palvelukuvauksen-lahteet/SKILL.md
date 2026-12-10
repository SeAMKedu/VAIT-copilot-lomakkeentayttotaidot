---
name: lue-palvelukuvauksen-lahteet
description: Lukee toimitetun sopimuksen ja liitteet kokonaan ja tallettaa todelliset tekstipoiminnat sekä täsmälliset lähdeotteet palvelukuvauksen vastauksille.
---

# Lue koko lähdeaineisto

Versio v4. Lue [tietosopimus](references/workflow-contract.md) ja
[lähdesäännöt](references/lahde-ja-paattelysaannot.md).

Syöte: run_context.json, sopimus, kaikki toimitetut liitteet ja käyttäjän
nimenomaiset vahvistukset. Tuotos: sources.json ja todelliset tekstipoiminnat.

Luetteloi kaikki tehtävän lähteet. Lue jokainen kokonaan huomioiden taulukot,
muut tekstiosat ja skannatut sivut työkalujen kykyjen mukaan.
.doc tarvitsee sitä todella lukevan työkalun tai muunnoksen; tiedostopäätteen
vaihtaminen ei ole muunnos.

Tallenna lukutyökalun palauttama koko teksti UTF-8-tiedostoksi.
Laske alkuperäisen ja tekstipoiminnan SHA-256. Kirjaa todellinen extraction_method,
coverage ja limitations. Älä väitä Office-avausta tai täydellistä lukemista,
ellei sitä toteutettu.

Muodosta sources.json tietosopimuksen mukaan. Jokaisella käytetyllä tiedolla
on tarkka passage.id, location ja quote. Guard tarkistaa otteen esiintymisen
tekstipoiminnassa. Älä muodosta tekstipoimintaa muistista tai vastausluonnoksesta.
Älä korvaa otteita yleislauseella "sopimuksen tiedot vahvistettu".

Täydennä otteita myös kenttäkartoituksen jälkeen. Etsi kunkin nykyisen
kysymyksen vastaus koko aineistosta. Ensimmäisen hakusanan puuttuminen
ei osoita tiedon puuttumista. Erota puuttuva tieto lukurajoitteesta.

Käyttäjän vahvistuksesta tallenna hänen todellinen viestinsä.
Lomakkeen esimerkit ja mallivastauksen tiedot eivät ole tämän asiakkaan
lähdenäyttöä ilman käyttäjän nimenomaista vahvistusta.
Älä käytä ulkoisia hakutuloksia asiakastietojen täydentämiseen.
Säilytä ristiriitaiset lähteet ja etusijan perusteet.
Älä muokkaa lähteitä tai Word-lomaketta.
