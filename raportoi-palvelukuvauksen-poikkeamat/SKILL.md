---
name: raportoi-palvelukuvauksen-poikkeamat
description: Raportoi palvelukuvauksen poikkeamat koko työlistasta, tarkistusten toteutumisen ja pilotin todellisen lopputilan.
---

# Raportoi todellinen lopputulos

Versio v4. Lue [tietosopimus](references/workflow-contract.md).

Syöte: fieldmap, sources, worklist ja kaikki ajon tarkistusraportit.
Tuotos: Tarkistuslista_[asiakas]_pilottitesti_[vvvv-kk-pp].md.

Käy koko työlista ja unclear-yksiköt läpi, myös manifestin ulkopuolelle
jääneet vastaukset. Älä rajaa raporttia yritettyihin muutoksiin.

Erota puuttuva sopimustieto, lähderistiriita, lukurajoite, epäselvä
kysymys/kohdistus, tekninen este tai puuttuva valikkovaihtoehto sekä
lopputuloksen virhe ja sisäinen ristiriita.

Kirjaa kustakin nykyinen osio/kysymys, havainto, täsmällinen lähde tai
raportin kohta, vaikutus luonnokseen ja tarvittava toimenpide.
Wordiin ei lisätä poikkeamahuomautuksia tai lähdeviitteitä.

Tee lyhyt toteumataulukko:
- kartoitetut vastausalueet
- lähteellä vahvistetut vastaukset
- kirjoitetut ja tarkistetut muutokset
- lähteellä vahvistetut ja tarkistetut säilytetyt arvot
- puuttuvat/ristiriitaiset/estyneet vastaukset
- epäselvät dokumenttiyksiköt.

Käytä todellisia raporttilukuja. Fields-määrä ei ole kysymysten määrä.
Tekninen onnistumisprosentti ei ole sopimustulkinnan osumatarkkuus.
Älä väitä semanttista tarkkuusprosenttia ilman hyväksyttyä vertailutotuutta.

Ilmoita ZIP/XML- ja kenttäarvojen tarkistus, mahdollinen täydellinen
OOXML-skeematarkistus, visuaalinen tarkistus sekä Microsoft Wordin toimintakoe.
Selitä tekemättömät tarkastukset.

Tila seuraa result-report.jsonia:
errors -> korjaamaton virhe, ei tarkistettu luonnos;
vain warnings -> osittainen luonnos;
ei kumpaakaan -> tarkistettu luonnos tehtyjen tarkastusten laajuudessa.

Jos toteutus estyi kokonaan, palauta lähteisiin perustuvat täyttöehdotukset
lomakkeen järjestyksessä. Älä väitä DOCX:n syntyneen.

Varmista palautettavien tiedostojen olemassaolo, uudelleenavaus ja nykyinen
output_sha256. Palauta Word-luonnos ja tarkistuslista. Säilytä sisäiset
raportit pilotin todentamista varten. Älä lähetä tuloksia asiakkaalle itse.
