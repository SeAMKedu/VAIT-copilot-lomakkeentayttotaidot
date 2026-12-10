# Word-kenttäsäännöt v4

Lue workflow-contract.md ja engine.md. Kartoita nykyinen lomake joka ajolla.
Tavalliset vastaussolut ja solun ympärille rakennetut SDT:t ovat mukana.
Älä päättele kaikkia tyhjiä soluja vastausalueiksi tai esitäyttöjä vakioehdoiksi.

Kohdista kysymyksen, tehtävän ja kontekstin merkityksestä. Käytä sitten
inventaarion part- ja uid-arvoja. Toistuva tag tai title ei yksin riitä.
Tämä ei ole pysyvä lomakemalli. Guard kopioi expected_text-arvon itse.

set_text korvaa vain koko tunnistetun vastausalueen. Jos alueella on myös
säilytettävä otsikko tai vakioehto, käytä replace_text-operaatiota
yksikäsitteiseen vastausjaksoon. Älä korvaa palvelulupausta tiivistelmällä.

select valitsee vain kentän oman täsmällisen näyttötekstin ja päivittää
teknisen arvon. Puuttuva vastausvaihtoehto on tekninen este, ei oikeus
muuttaa kenttää tavalliseksi tekstiksi. set_checkbox käyttää JSON true/false
ja edellyttää lähteellä vahvistettua vastausta kyseiseen kysymykseen.
Kaksitilainen false ei kuvaa epävarmuutta: epäselvä rasti kirjataan blocked.

Tekstivastauksen neutralointi: tyhjä merkkijono. Valikon neutralointi:
selvästi neutraali, kentän oma vaihtoehto. Epäselvä neutraali tila: blocked.
Puutehuomautus ei kuulu Wordiin. Säilytä otsikot, vakioehdot, solujen ja
kappaleiden muotoilu sekä toimivat ohjausobjektit. Fonttiväri on 00B050.

Älä muokkaa samaa aluetta samassa manifestissa sekä soluna että sen
sisältämänä kappaleena tai ohjausobjektina. Yhteisen vastausalueen
alikysymykset pitää käsitellä yhtenä perusteltuna kokonaisuutena.

Moottori ei poista suojausta tai lukitusta eikä tasoita monimutkaista
rakennetta tekstiksi. Verify koskee manifestikohteita; guard ja todellinen
koko dokumentin lähdetarkistus tarvitaan lisäksi. ZIP/XML-tarkistus
ei ole täydellinen OOXML-skeematarkistus, visuaalinen tarkistus eikä
Microsoft Wordin kenttien toimintakoe.
