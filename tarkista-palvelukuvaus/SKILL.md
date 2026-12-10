---
name: tarkista-palvelukuvaus
description: Vertaa koko tallennettua palvelukuvausta nykyiseen lomakkeeseen ja lähteisiin sekä tarkistaa valinnat, kattavuuden ja sisäiset ristiriidat.
---

# Tarkista koko tallennettu tulos

Versio v4. Lue [tietosopimus](references/workflow-contract.md).

Syöte: ajon työaineistot, alkuperäinen lomake, sopimus liitteineen ja OUTPUT.docx.
Tuotos: verify-report.json, semantic-review.json ja result-report.json.

Suorita ajokontekstin engine_path-polulla:
python ENGINE verify OUTPUT.docx manifest.json --report verify-report.json

Lue sen jälkeen alkuperäinen lomake ja tallennettu tulos kokonaan rinnakkain
kannesta ja ensimmäisestä taulukosta loppuun. Älä tarkista vain manifestirivejä.
Käy jokaisesta vastauksesta ketju:
nykyinen kysymys -> tarkka lähdeote -> tallennettu vastaus -> oikea sijainti.

Tarkista myös keep-tilaan jääneet arvot. Etsi alkuperäisestä lomakkeesta
vastausalueita, joita kartasta puuttuu. Lisää löydetyt alueet karttaan ja
työlistaan, ratkaise ja täytä ne. Fieldmap ei yksin todista omaa kattavuuttaan.

Varmista, että lähteestä löytyvä tieto on vastattu jokaisessa sitä kysyvässä
kohdassa. Tyhjälle tai valitsemattomalle vastaukselle pitää olla syy.
Lähteellä vahvistetun tiedon kohdalle ei saa jäädä aputekstiä tai
XX.XX.20XX-paikkamerkkiä. Tarkista rakenteen, vakiosisällön ja lähteiden säilyminen.

Tee neljä nykyiseen dokumenttiin perustuvaa ristiriitatarkistusta:
- dates: sama ajankohta kannessa, aloituskuvauksessa ja muissa kohdissa
- responsibilities: sama tehtävä vastuuvalikossa ja palvelutekstissä
- systems: ohjelmisto, oma järjestelmä, integraatiot ja Kyllä/Ei-rastit
- repeated_facts: sama asiakastieto eri vastausalueissa.

Eri tehtävien erilaiset vastuut eivät itsessään ole ristiriita.
Kirjaa todelliset answer_ids ja havainnot semantic-review.jsoniin vasta
tarkistuksen jälkeen. Laske nykyinen output_sha256. Älä generoi passed-
merkintöjä automaattisesti; estynyt vastaus pysyy unresolved-tilassa.

Renderöi ja tarkista sivut visuaalisesti, jos luotettava työkalu on käytettävissä.
Kokeile kenttiä Microsoft Wordissa vain, jos Word on käytettävissä.
Kirjaa checks-tilat totuudenmukaisesti.

Suorita:
python GUARD check-result --inventory inventory.json --map fieldmap.json --worklist worklist.json --sources sources.json --manifest manifest.json --output OUTPUT.docx --semantic-review semantic-review.json --report result-report.json

Guard tarkistaa koko työlistan, manifestin säilymisen ja tekniset arvot.
Errors vaatii korjauksen. Warnings merkitsee osittaista luonnosta.
Korjaa kartta/työlista, generoi manifesti uudelleen ja toista täyttö sekä
tarkistukset. Tarkistuksen jälkeinen muutos vaatii uuden tarkistuksen ja tarkisteen.
