![Älykkäät teknologiat](https://storage.googleapis.com/seamk-production/2022/04/2b1d63e0-alykkaat-teknologiat_highres_2022-768x336.jpg)
![EPLiitto logo](https://github.com/SeAMKedu/VAIT-tekoaly-rag/blob/main/kuvat/EPLiitto_logo_vaaka_vari.jpg)
![EU osarahoitus](https://github.com/SeAMKedu/VAIT-tekoaly-rag/blob/main/kuvat/FI_Co-fundedbytheEU_RGB_POS.png)

# VAIT – Palvelukuvauksen täyttäminen Copilot-agentilla

Seitsemän Microsoft Copilot -agentin taitoa ja Python-työkalut, joilla sopimusaineistosta laaditaan talous- ja palkkahallinnon palvelukuvausluonnos Wordiin. Kokonaisuus kehitettiin SEAMKin vAI:lla tuottavuutta? -hankkeen pilotissa yhdessä Priima Yrityslaskennan kanssa.

## Sisällysluettelo

- [Teknologiapilotti](#teknologiapilotti)
- [Hanketiedot](#hanketiedot)
- [Kuvaus](#kuvaus)
- [Tavoitteet](#tavoitteet)
- [Asennus ja käyttö](#asennus-ja-käyttö)
- [Tulokset](#tulokset)
- [Toteuttajat](#toteuttajat)

## Teknologiapilotti

Priima Yrityslaskennan pilotissa kokeiltiin, miten Microsoft Copilot -agentti voi siirtää asiakkaan sopimuksesta ja liitteistä löytyvät tiedot olemassa olevaan talous- ja palkkahallinnon Word-lomakkeeseen. Pilotti kuuluu hankkeen työpakettiin 2 (Tuottavuuspilotit). [Pilotin raportti (PDF)](https://projektit.seamk.fi/app/uploads/2026/11/Priima-Pilotin-raportti.pdf)

## Hanketiedot

| | |
| --- | --- |
| Hankkeen nimi | vAI:lla tuottavuutta? |
| Rahoitus | Euroopan unionin osarahoittama. Euroopan aluekehitysrahasto (EAKR), Etelä-Pohjanmaan liitto. |
| Päätoteuttaja | Seinäjoen Ammattikorkeakoulu Oy |
| Osatoteuttajat | Tampereen korkeakoulusäätiö sr ja Vaasan yliopisto |
| Hankkeen aikataulu | 1.8.2024–31.12.2026 |

[Hankkeen verkkosivut](https://projektit.seamk.fi/alykkaat-teknologiat/vailla-tuottavuutta/)

## Kuvaus

Agentti lukee sopimusaineiston, kartoittaa Word-lomakkeen vastauskohdat ja yhdistää vastaukset lähteisiin. Python-pohjainen DOCX-moottori kirjoittaa vahvistetut arvot lomakkeen kopioon ja tarkistaa tallennetut kenttäarvot. Työnkulun tarkistin muodostaa kirjoitussuunnitelman ja tarkistaa, että kartoitus ja työlista kattavat lomakkeen. Asiantuntija tarkistaa vastausten sisällön ja sijainnin.

### Taitopaketit

| Vaihe | Taito | Tehtävä |
| --- | --- | --- |
| 1 | `tayta-palvelukuvaus` | Valmistelee ajon ja ohjaa työnkulkua. Sisältää Python-työkalut ja testit. |
| 2 | `lue-palvelukuvauksen-lahteet` | Lukee sopimuksen ja liitteet sekä tallentaa käytetyt lähdeotteet. |
| 3 | `kartoita-palvelukuvauslomake` | Tunnistaa lomakkeen kysymykset ja vastausalueet, myös valikot ja valintaruudut. |
| 4 | `ratkaise-palvelukuvauksen-tiedot` | Ratkaisee vastaukset lähteiden perusteella ja kirjaa puuttuvat tiedot tai ristiriidat. |
| 5 | `kirjoita-palvelukuvaus` | Muodostaa kirjoitussuunnitelman ja täyttää lomakkeen kopion DOCX-moottorilla. |
| 6 | `tarkista-palvelukuvaus` | Vertaa tallennettua luonnosta lomakkeeseen ja lähteisiin. |
| 7 | `raportoi-palvelukuvauksen-poikkeamat` | Kokoaa avoimet kohdat ja tarkistusten tulokset. |

## Tavoitteet

Pilotin tavoitteena oli vähentää tietojen käsin siirtämistä ja tuottaa asiantuntijan tarkistettavaksi Word-luonnos sekä erillinen tarkistuslista. Tarkistuslista kokoaa puuttuvat tiedot, ristiriidat ja tekniset esteet.

## Asennus ja käyttö

### Vaatimukset

- Microsoft Copilot -agenttiympäristö, jossa agentti voi käyttää taitopaketteja, käsitellä tiedostoja ja suorittaa Python-työkaluja.
- Python 3.10 tai uudempi sekä `lxml`. Riippuvuus on määritelty `tayta-palvelukuvaus`-paketin `requirements.txt`-tiedostossa.
- Kokeilua varten oma DOCX-lomake, sopimus ja siihen kuuluvat liitteet. Pakettien esimerkki- ja testitiedot ovat synteettisiä.

### Copilot-agentin käyttö

1. Lisää kaikki seitsemän (v4-)taitopakettia agentin käyttöön ZIP-tiedostoina. Paketeissa on kunkin vaiheen `SKILL.md` ja siinä viitatut tiedostot.
2. Anna agentille käsiteltävä DOCX-lomake, sopimus ja liitteet. Käynnistä työnkulku taidolla `tayta-palvelukuvaus`.
3. Käy läpi palautettu Word-luonnos ja tarkistuslista. Vertaa erityisesti tehtäväkohtaisia vastuita ja vastausten sijoittelua alkuperäiseen lomakkeeseen ja sopimusaineistoon.

### Python-työkalujen kokeilu

Pura `tayta-palvelukuvaus`-paketti ja suorita komennot puretun paketin juuressa. Testit muodostavat omat synteettiset aineistonsa.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Komennot lomakkeen inventointiin, muokkaamiseen ja tarkistukseen ovat saman paketin ohjeessa `references/engine.md`.

## Tulokset

Pilotissa syntyi osittain täytetty Word-palvelukuvaus. Mallivastauksen 28 täytetystä vastuuvalinnasta 9 vastasi mallia. Neljässä kohdassa vastuutaho poikkesi mallista ja 15 valintaa jäi neutraaliin tilaan. Luonnos vaati asiantuntijan korjauksia myös vastausten kohdistuksessa. Aineistossa ei ollut vertailukelpoista työajan mittausta.

## Toteuttajat

SEAMKin vAI:lla tuottavuutta? -hanke.
