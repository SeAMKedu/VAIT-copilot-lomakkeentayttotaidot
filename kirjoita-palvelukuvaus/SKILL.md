---
name: kirjoita-palvelukuvaus
description: Muodostaa manifestin koko työlistasta kattavuus- ja lähdetarkistuksen kautta ja täyttää nykyisen Word-lomakkeen deterministisellä moottorilla.
---

# Kirjoita vastaukset tarkistimen kautta

Versio v4. Lue [tietosopimus](references/workflow-contract.md),
[kenttäsäännöt](references/word-kenttasaannot.md) ja
[manifestin skeema](references/manifest.schema.json).

Syöte: run_context.json, template.docx, inventory.json, fieldmap.json,
sources.json ja worklist.json.
Tuotos: manifest.json, plan-report.json, DOCX ja apply-report.json.

Käytä ajokontekstin engine_path- ja guard_path-polkuja.
Skriptit tulevat tayta-palvelukuvaus-taidosta. Älä oleta sisarhakemistoa
tai generoi korvaavaa DOCX/XML-muokkausskriptiä.

Suorita:
python GUARD plan --inventory inventory.json --map fieldmap.json --worklist worklist.json --sources sources.json --manifest manifest.json --report plan-report.json

Guard muodostaa manifestin. Se vaatii koko kartan, jokaisen vastauksen
työlistan ja lähdeotteiden löytymisen todellisesta tekstipoiminnasta.
Errors estää kirjoittamisen. Korjaa lähtöpäätös tai kirjaa todellinen
kenttäkohtainen este blocked-tilaan ja suorita plan uudelleen.
Warnings ja can_write=true sallivat muiden vahvistettujen vastausten täytön.

Operaatiot: select valikon täsmälliselle vaihtoehdolle, set_checkbox
vahvistetulle rastivastaukselle, set_text koko vastausalueelle ja
replace_text rajatulle tekstijaksolle. Säilytä otsikot ja vakioehdot.
Moottori käyttää vihreää väriä 00B050.

Suorita:
python ENGINE apply template.docx manifest.json OUTPUT.docx --report apply-report.json

Lue koko raportti ja kenttävirheet. Osittainen tulos säilyttää onnistuneet muutokset.
Korjaa kartta/työlista -> guard plan -> apply muuttumattomasta template.docx-kopiosta.
Älä poista epäonnistunutta kysymystä tai muutosta pelkästään raportin
saamiseksi vihreäksi. Jos toteutus estyy, vastaus jää blocked-tilaan
työlistassa ja poikkeamalistassa.

Apply tallentaa ja avaa tuloksen uudelleen. Se ei korvaa koko tiedoston
lähde-, merkitys-, kattavuus- ja visuaalista tarkistusta.
