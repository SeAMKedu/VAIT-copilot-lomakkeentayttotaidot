# Ajokohtainen tietosopimus v4

Kaikki seitsemän taitoa ovat versiota v4. Moottori on 1.1.0 ja workflow_guard
1.0.0. Käytä samaa run_context.json-tiedostoa kaikissa vaiheissa.
Nimet ja luettelot muodostetaan nykyisestä dokumentista; tämä ohje ei sisällä
asiakkaan mallikohtaisia kenttiä tai vastauksia.

## Tiedostot ja tilat

- template.docx: tämän ajon muuttumaton lähtökopio.
- inventory.json: moottorin inventaario, sha256, document_path, fields,
  structure ja review_units.
- fieldmap.json: kaikkien lukuyksiköiden luokittelu ja loogiset vastausalueet.
- sources.json: todellisten lähteiden tekstipoiminnat ja tarkat lähdeotteet.
- worklist.json: jokaisen vastausalueen päätös ja kirjoitustapa.
- manifest.json: guardin generoima moottorin muutoslista.
- apply-report.json ja verify-report.json: tekninen tulos.
- semantic-review.json: koko lopputuloksen lähde- ja merkitystarkistus.
- result-report.json: guardin kokoava tulos.

Lue raportin errors ja warnings. Guardin paluuarvo 1 tarkoittaa estävää
rakenteellista tai sisältöpäätöksen virhettä: korjaa se ennen kirjoittamista.
Paluuarvo 2 tarkoittaa täydellisesti kirjattua osittaista tulosta;
can_write=true sallii muiden vahvistettujen vastausten kirjoittamisen.
Paluuarvo 0 koskee vain kyseisen tarkistuksen kattamaa laajuutta.

Moottorin apply/verify-paluuarvot ovat 0 onnistunut, 2 kenttäkohtainen
osittainen tulos ja 1 yleinen tekninen este. Guard ja moottori eivät tulkitse
sopimuksen merkitystä itsenäisesti. Semanttiset tarkistukset on tehtävä
todellisista tiedostoista; älä generoi hyväksymismerkintöjä automaattisesti.

## fieldmap.json

template_sha256: inventaarion sha256.

units: täsmälleen yksi merkintä jokaista inventory.review_units-yksikköä kohti:
- unit_uid: inventaarion tunniste
- classification: answers | fixed | unclear
- reason: luokittelun konkreettinen peruste
- answer_ids: tämän yksikön vastausten id:t.

review_units kattaa jokaisen taulukkorivin sekä taulukoiden ulkopuoliset
kappaleet myös ylä-/alatunnisteissa. Lue yksikön koko teksti ja kentät.
Otsikko, vakioehto ja ulkoasun tyhjä alue voidaan luokitella fixed-tilaan.
Älä merkitse kysymystä vakiosisällöksi vain siksi, ettei vastausta löytynyt.

answers:
- id: yksilöllinen loogisen vastausalueen tunniste
- unit_uid: nykyisen kysymyksen lukuyksikkö
- target_uid: inventaarion tekninen kohde tästä yksiköstä
- question: lomakkeen todellinen kysymys ja tarpeellinen konteksti
- subquestions: valinnainen luettelo, jos sama vastausalue kysyy useita asioita.

fixed_targets:
- target_uid ja reason jokaiselle aidosti kiinteälle tekniselle
  sisältöohjausobjektille tai valintaruudulle.

Jokainen tekninen SDT/legacy/valintaruutu pitää kohdistaa vastaukseen tai
nimetä perustelluksi fixed_target-kohteeksi. Pelkkä "ei täytetä" ei ole peruste.
Tavalliset solut ja kappaleet tunnistetaan tekstin merkityksestä.
Sisäkkäiset tekniset kohteet eivät tarkoita eri kysymyksiä:
valitse yksi tarkka kirjoituskohde kutakin vastausaluetta kohti.
Jos samassa solussa on nimi ja osoite, käsittele molemmat alikysymykset
yhdessä vastauksessa tai valitse erilliset kappaleet, kun rakenne sallii sen.
Älä kohdista samaa solua kahteen ristiriitaiseen muutokseen.

## sources.json

files: luettelo kaikista tehtävän sopimuksista, toimitetuista liitteistä
ja käyttäjän nimenomaisista vahvistuksista.

Kustakin:
- id, role: contract | attachment | user_confirmation
- file_path ja sha256: alkuperäinen paikallinen lähde (ei tarvita user_confirmation-roolissa)
- text_path ja text_sha256: talletettu todellinen UTF-8-tekstipoiminta
- coverage: complete | partial
- limitations: lukemisen rajoitteet
- extraction_method: todellisuudessa käytetty menetelmä
- passages: id, location ja quote kullekin käytetylle lähdekohdalle.

Tallenna lukutyökalun tosiasiassa palauttama teksti text_path-tiedostoon.
Älä luo tekstipoimintaa muistista tai valmiin vastausluonnoksen perusteella.
Guard tarkistaa tekstin tarkisteen ja että quote esiintyy siinä
(valkoisten merkkien ero sallitaan). Se ei todista tekstipoiminnan
vastaavuutta binäärilähteeseen: tarkista tämä lukemalla lähde.

location on sivu/otsikko/kohta tai muu täsmällinen tunniste.
Kokonaisen sopimuksen nimi ei yksin ole riittävä lähdekohta.
Täydellistä lukemista ei saa väittää, jos skannattuja tai muita osia jäi lukematta.
Käyttäjän vahvistuksesta tallenna hänen viestinsä, älä agentin tulkintaa siitä.
Mallivastaus ei ole asiakastiedon lähde ilman käyttäjän nimenomaista vahvistusta.

## worklist.json

template_sha256 ja items: täsmälleen yksi merkintä jokaista answers.id:tä kohti.

Merkintä:
- id
- decision: confirmed | missing | conflict | not_applicable | blocked
- mode: change | keep | clear | blocked
- action: set_text | replace_text | select | set_checkbox
- value: tavoiteltu tallennettava merkkijono tai JSON-totuusarvo
- old_text: vain replace_text-operaatiossa
- evidence: [{"source_id": "...", "passage_id": "..."}]
- reason: sisältöpäätöksen ja mahdollisen esteen täsmällinen perustelu.

confirmed ja not_applicable tarvitsevat lähdenäytön.
conflict tarvitsee vähintään kaksi lähdeotetta.
missing/conflict/blocked eivät oikeuta säilyttämään lähteetöntä esitäyttöä:
käytä clear tai blocked. Kaksitilaisen valintaruudun false ei tarkoita
"ei tiedetä": käytä epäselvässä tapauksessa blocked ja raportoi tila.
Tekstikentän neutralointi on ""; valikon neutralointi vaatii sen oman
selvästi neutraalin vaihtoehdon. Epäselvä neutraali tila -> blocked.

keep vaatii lähdenäytön ja saman näkyvän sekä teknisen arvon.
Jos valikon tai valintaruudun tekninen tila ei täsmää, käytä change.
confirmed-vastausta ei saa poistaa clear-tilalla.
blocked ei poista vastausaluetta työlistasta.

Guard muodostaa manifestin vain change/clear-riveistä. Se kopioi ajantasaisen
expected_text-arvon ja tarkan part/uid-selectorin inventaariosta.
Älä valitse kohdetta ensimmäisen osuman, lyhimmän tekstin tai tyhjyyden perusteella.

## semantic-review.json

template_sha256 ja output_sha256 sitovat tarkistuksen todelliseen
lähtö- ja tulostiedostoon.

answers: yksi merkintä jokaiselle fieldmap.answers.id:lle:
- id
- question_checked, evidence_checked, location_checked: JSON-totuusarvot
- result: passed | failed | unresolved
- reason: tarkistuksessa tehty konkreettinen havainto.

Lue tallennettu DOCX ja lähdekohta ennen passed-tilaa.
Puuttuva tai estynyt vastaus on unresolved, vaikka se neutraloitiin oikein.

consistency: täsmälleen neljä merkintää:
- topic: dates | responsibilities | systems | repeated_facts
- answer_ids: asiaan liittyvät vastausalueet
- result: passed | failed | unresolved | not_applicable
- reason: mitä todellisia kohtia verrattiin tai miksi aihe ei sovellu.

Tarkista erityisesti samaan asiaan liittyvien taulukoiden ja tekstien
päivämäärät, vastuut, järjestelmät, integraatiot ja toistuvat asiakastiedot.
Yhden kentän täyttäminen ei korvaa vastaamista toiseen samaa asiaa kysyvään kohtaan.
Kyllä/Ei-valinta ja sitä koskeva teksti eivät saa olla ristiriidassa.

checks:
- visual: {"status": "done|partial|unavailable", "note": "..."}
- word: {"status": "done|partial|unavailable", "note": "..."}.

Merkitse done vain toteutuneen tarkastuksen perusteella.
ZIP/XML-tarkistus ei ole täydellinen OOXML XSD -validointi eikä Word-toimintakoe.

## Lopputulos

errors: korjausta vaativa virhe; tiedostoa ei saa nimetä tarkistetuksi.
warnings: osittainen luonnos; luettele puuttuvat tiedot ja tarkistusrajoitteet.
Molemmat tyhjiä: tarkistettu luonnos tehtyjen tarkistusten laajuudessa.
Ilmoita Word-toimintakokeen tila aina erikseen.

Kattavuusmittari kertoo käsitellyt vastausalueet ja lähdenäytön tilan.
Älä laske moottorin teknisten kenttien kokonaismäärästä osumatarkkuutta.
Älä raportoi semanttista tarkkuusprosenttia ilman erikseen hyväksyttyä vertailutotuutta.
