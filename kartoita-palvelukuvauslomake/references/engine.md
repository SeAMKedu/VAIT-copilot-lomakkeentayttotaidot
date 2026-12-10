# DOCX Form Engine 1.1.0

## Asennus ja komennot

Python 3.10 tai uudempi ja lxml. Seuraavat suhteelliset asennus- ja
testikomennot suoritetaan AINOASTAAN tayta-palvelukuvaus-taidon hakemistosta.
Muiden taitojen hakemistoissa ei ole scripts-, tests- tai requirements.txt-
tiedostoja. Ne käyttävät run_context.jsonin python-, engine_path- ja
guard_path-arvoja absoluuttisina polkuina:

```sh
python -m pip install -r requirements.txt
python scripts/docx_form_engine.py inspect TEMPLATE.docx --report inventory.json
python scripts/docx_form_engine.py apply TEMPLATE.docx manifest.json OUTPUT.docx --report apply-report.json
python scripts/docx_form_engine.py verify OUTPUT.docx manifest.json --report verify-report.json
python -m unittest discover -s tests -v
```

Polut voivat olla absoluuttisia. Lainaa välilyöntejä sisältävät polut.
Muokkaus ei edellytä Microsoft Wordin asentamista.

## Manifesti

Katso [manifest.schema.json](manifest.schema.json) ja
[manifest.example.json](manifest.example.json).
Esimerkin nollatarkiste ja uid ovat paikkamerkkejä: korvaa ne inventaariosta.

Moottori tarkistaa manifestisopimuksen omalla tiukalla validaattorillaan;
erillistä jsonschema-kirjastoa ei tarvita. JSON Schema on ulkoisia työkaluja varten.
Lisäksi moottori vaatii yksilölliset change.key-arvot, yksikäsitteiset selectorit,
ajantasaisen expected_text-arvon ja päällekkäisyydettömät kohteet.

Selector: `part` ja täsmälleen yksi `tag`, `title`, `id`,
`legacy_name` tai `uid`. Valinnainen `context` on täsmällinen inventaarion
kontekstiteksti, ei hakusana. Jos context annetaan, lisää selector.target_uid
arvoksi kohteen inventaarion uid. Näin sama kohde tunnistetaan tallennuksen
jälkeen, vaikka rivin sisältö muuttuu. UID toimii vain samassa lähtöversiossa.
Tag ei yksin takaa yksikäsitteisyyttä. Käytä tarvittaessa context-arvoa
tai inventaarion uid:tä. Älä syötä XPathia selectoriksi.

Operaatiot:
- set_text: value on merkkijono, myös tyhjä sallitaan.
- replace_text: lisäksi old_text; sen on esiinnyttävä täsmälleen kerran.
- select: value on valikon täsmällinen näyttöteksti.
- set_checkbox: value on JSON true/false.

Jokaisessa muutoksessa expected_text on inventaarion current_text.
defaults.font_color on oletuksena 00B050.

## Tuki

- Yksinkertaiset tavalliset taulukkosolut ja kappaleet.
- Rajattu tekstijakson korvaus yksinkertaisessa kappaleessa.
- Modernit teksti-SDT:t, alasvetovalikot, yhdistelmäruudut ja w14-valintaruudut.
  Myös yhden yksinkertaisen taulukkosolun ympärille rakennetut SDT:t.
- Erilliset tekstirastit ☐/☒/☑ sekä tunnistettu Wingdings 2 F052 -rasti.
  Symbolirasti tallennetaan muotoon Segoe UI Symbol 2610/2612. Muut
  fonttikohtaiset symbolikoodit eivät kuulu tuettuihin valintaruutuihin.
- Yhteen XML-lehtielementtiin, tekstisolmuun tai attribuuttiin sidottu
  sisältöohjausobjekti. Valikko tallentaa näyttötekstin ja teknisen arvon.
- Yhden yksinkertaisen kappaleen sisäiset legacy-tekstikentät, valikot
  ja valintaruudut, joilla on begin/separate/end-kenttärajat.
- document, header, footer, footnotes, endnotes ja comments -osat.
  Tekstikehyksen yksinkertainen tekstikappale voi löytyä samasta XML-osasta.

Säilyttää ZIP-jäsenet ja muokkaamattomien osien tavut. Kohteen
kappale- ja solumuotoilu säilytetään; uudet vastaukset saavat vihreän värin.
Alkuperäistä tiedostoa ei saa käyttää tulostiedostona.

## Rajat

- Ei Strict-OOXML:ää, salattuja, suojattuja tai digitaalisesti allekirjoitettuja
  dokumentteja muokattavaksi. Suojaus tai lukitus raportoidaan.
- Ei jaettuja XML-sidontoja, joissa samaan XML-kohteeseen liittyy useita
  sisältöohjausobjekteja. Niiden automaattinen päivittyminen voisi muuttaa
  hyväksymättömiä kohteita.
- Ei päivämäärä-/kuva-/toistuvien osioiden sisältöohjausobjektien muokkausta.
- Ei muutosten seurannan, sisäkkäisten kenttien, hyperlinkkien, kuvien tai
  muiden monimutkaisten rakenteiden tasoittamista tekstiksi.
- Ei legacy-kenttiä yli kappalerajojen eikä laskettuja/numeerisia/päivämäärä-
  legacy-tekstikenttiä.
- Ei OCR:ää, sopimuksen tulkintaa, visuaalista tarkistusta tai Wordin käyttöä.
- Verify tarkistaa manifestikohteet. Se ei todista koko lomakkeen
  semanttista kattavuutta eikä vastauksen lähdeperustaa.
- XML:n ja ZIP:n tarkistus ei ole täydellinen OOXML XSD -validointi.
- Pakkauksen purkamaton koko rajoitetaan 256 MiB:iin.

Tukemattomat kohteet näkyvät inventaariossa supported=false ja syyllä.
Lukittujen ja monimutkaisten kohteiden tietoja voi käyttää lukemiseen.
Käsittele ne työlistassa ja raportoi este; älä ohita niitä hiljaisesti.

## Virheiden käsittely

0: komento onnistui tarkistamassaan laajuudessa.
2: kenttäkohtainen virhe tai osittainen tulos; lue raportti.
1: yleinen este, kuten väärä tarkiste tai virheellinen manifesti.

Apply käsittelee kenttävirheet erikseen, säilyttää onnistuneet muutokset,
tallentaa atomisesti, avaa tulostiedoston uudelleen ja sisällyttää
post_verify-raportin. Suorita silti erillinen verify.

Älä palauta vanhaa samannimistä tulostiedostoa uuden epäonnistuneen ajon
tuloksena: tarkista raportin ajotulos ja output_sha256.
Uuden ajon työhakemisto estää vanhojen raporttien sekoittumisen.

## OOXML-lähteet

- https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.databinding
- https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.sdtcontentdropdownlist.lastvalue
- https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.office2010.word.sdtcontentcheckbox
- https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.dropdownlistformfield

## Kattavuuden vartija

Inventaarion document_path osoittaa muuttumattomaan lähtökopioon.
review_units sisältää kaikki taulukkorivit ja taulukoiden ulkopuoliset
kappaleet. Se ei ole valmis semanttinen kenttäkartta.

workflow_guard.py varmistaa kartan täydellisyyden uutta lähtödokumentin
inventaariota vasten sekä lähdeotteiden löytymisen talletetusta tekstistä.
Se generoi manifestin ja tarkistaa lopuksi sen muuttumattomuuden ja
semanttisen tarkistuksen kattavuuden. Katso workflow-contract.md.

Guard ei todista lähdetulkinnan oikeellisuutta eikä käsin kirjoitettujen
passed-merkintöjen todenperäisyyttä. Lähteet ja lopputulos pitää todella lukea.
