---
name: kartoita-palvelukuvauslomake
description: Kartoittaa nykyisen palvelukuvauksen jokaisen taulukkorivin, vastausalueen ja teknisen kohteen sekä estää osioiden ja solutason valikoiden ohittamisen.
---

# Kartoita nykyinen lomake kokonaan

Versio v4. Lue [tietosopimus](references/workflow-contract.md) ja
[kenttäsäännöt](references/word-kenttasaannot.md).

Syöte: run_context.json, template.docx ja inventory.json.
Tuotos: fieldmap.json ja map-report.json.

Lue dokumentti alusta loppuun. Käy kaikki review_units läpi:
kansi, ensimmäinen taulukko, myöhemmät palvelut, ylä-/alatunnisteet ja muut osat.
Älä muodosta karttaa lähteestä valmiiksi löytyneiden tietojen tai manifestin perusteella.

Täydennä jokaisen yksikön classification, reason ja answer_ids.
Tunnista vastausalue kysymyksen ja kontekstin perusteella. Tyhjä solu ei aina
ole vastausalue; esitäytetty vastaus ei ole automaattisesti vakiosisältöä.
Käytä fixed-tilaa vain perustellulle vakiosisällölle tai ulkoasun alueelle.

Luo answers-merkintä jokaisesta vastausalueesta. Tallenna nykyinen question,
unit_uid ja target_uid. Kirjaa yhteisen vastausalueen alikysymykset subquestions-listaan.
Saman teknisen kohteen päälle ei tehdä useita ristiriitaisia muutoksia.

Varmista teknisen kohteen merkitys nykyisestä dokumentista.
Älä käytä ensimmäistä osumaa, cand[0]-valintaa, lyhintä tekstiä,
ensimmäistä tyhjää solua tai pysyvää sarakeindeksiä.
Toistuva tag tai title ei yksin ole yksikäsitteinen.
UID kohdistaa tämän version, ei aiempaa mallia.
Epäselvä alue jää unclear-tilaan perusteluineen, muut alueet käsitellään.

Moottori tukee tavallisia vastaussoluja sekä yhden solun ympärille rakennettuja
teksti- ja valikko-SDT:itä. Tutki supported=false aina kenttäkohtaisesti.
Älä yleistä yhden kohteen virhettä kaikkien valikoiden esteeksi.

Tunnista erikseen ohjelmiston nimiteksti, ohjelmistovalikko, integraatiot
ja asiaan liittyvät Kyllä/Ei-rastit. Tunnista tekninen valintaruutu,
tuettu teksti-/symbolirasti ja vakiosymboli niiden merkityksen perusteella.

Jokainen tekninen ohjausobjekti on answers-kohde tai perusteltu fixed_target.
Tuen ulkopuolinen kysymys säilyy kartassa. Älä muuta kysymystä fixed-tilaan
puuttuvan vastauksen tai tarkistusvirheen kiertämiseksi.

Suorita ajokontekstin guard_path-polulla:
python GUARD check-map --inventory inventory.json --map fieldmap.json --report map-report.json

Guard vertaa inventaariota uudelleen todelliseen lähtödokumenttiin.
Korjaa errors; säilytä warnings jatkokäsittelyssä.
