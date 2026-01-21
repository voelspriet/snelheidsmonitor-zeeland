# Snelheidsmonitor Zeeland

![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)
![License: CC0](https://img.shields.io/badge/license-CC0%201.0-green.svg)
![Data: Open](https://img.shields.io/badge/data-open%20data-brightgreen.svg)
![Journalistiek](https://img.shields.io/badge/purpose-data%20journalistiek-orange.svg)

**Data-gedreven verkeersveiligheidsanalyse voor journalisten**

*"Op 78% van de Zeeuwse provinciale wegen rijdt meer dan 15% van het verkeer structureel te hard. Deze tool maakt dat zichtbaar."*

---

## Waarom deze tool?

### Het probleem

In april 2025 publiceerde de Provincie Zeeland een lijst van 18 "gevaarlijkste provinciale wegen", gebaseerd op waar ongevallen plaatsvonden. Maar **ongevallendata vertelt maar de helft van het verhaal**:

| Aanpak provincie | Wat ontbreekt |
|------------------|---------------|
| Reactief: waar vielen slachtoffers? | Preventief: waar wordt structureel te hard gereden? |
| Historisch: data sinds 2013 | Actueel: wat gebeurt er nu? |
| Statisch: eenmalige lijst | Dynamisch: hoe ontwikkelt het zich? |

### De oplossing

Deze tool haalt **actuele snelheidsdata** op van de Nederlandse Databank Wegverkeer (NDW) en analyseert:

- **Waar** wordt structureel te hard gereden?
- **Hoeveel** te hard? (V85-meting)
- **Hoe ontwikkelt** het zich over tijd?
- **Welke wegen** mist de provincie in haar prioriteitenlijst?

---

## Belangrijkste bevindingen

> **Analyse periode:** december 2023 – juli 2025
> **Meetpunten:** 81 locaties op 39 provinciale wegen
> **Brondata:** 3.169 maandelijkse metingen

### Kerngetallen

| Bevinding | Waarde |
|-----------|--------|
| Meetpunten met V85 > snelheidslimiet | **78%** |
| Hoogste overschrijding | **+25 km/h** (N286 Poortvlietsedijk) |
| Wegen met >10 km/h overschrijding | **22** |
| Probleemwegen niet op provinciale lijst | **11** |

### Top 5 hardrijderswegen

| Rang | Weg | Locatie | Limiet | V85 | Overschrijding |
|------|-----|---------|--------|-----|----------------|
| 1 | N286 | Poortvlietsedijk, Poortvliet | 80 km/h | 105 km/h | **+25 km/h** |
| 2 | N666 | Bernhardweg Oost, 's-Gravenpolder | 80 km/h | 96 km/h | **+16 km/h** |
| 3 | N673 | Zanddijk, Yerseke | 60 km/h | 76 km/h | **+16 km/h** |
| 4 | N252 | Westelijke Kanaalweg, Sluiskil | 80 km/h | 95 km/h | **+15 km/h** |
| 5 | N290 | Guido Gezellestraat, Terneuzen | 80 km/h | 95 km/h | **+15 km/h** |

### Wegen met hoge V85 die NIET op provinciale prioriteitenlijst staan

| Weg | Locatie | Overschrijding | Opmerking |
|-----|---------|----------------|-----------|
| N673 | Zanddijk, Yerseke | +16 km/h | 60 km/h zone! |
| N666 | Bernhardweg Oost, 's-Gravenpolder | +16 km/h | |
| N653 | Delingsdijk, Kerkwerve | +15 km/h | |
| A256 | Deltaweg, Goes | +14 km/h | 440.000 voertuigen/mnd |
| N62 | Sloeweg/Tractaatweg | +13-14 km/h | |

---

## Hoe werkt het?

### Dataflow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         DATAFLOW                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │   NDW        │    │   WFS        │    │   Python     │          │
│  │   Floating   │───▶│   Service    │───▶│   Script     │          │
│  │   Car Data   │    │   Zeeland    │    │              │          │
│  └──────────────┘    └──────────────┘    └──────────────┘          │
│                                                 │                    │
│                                                 ▼                    │
│                                          ┌──────────────┐          │
│                                          │   SQLite     │          │
│                                          │   Database   │          │
│                                          └──────────────┘          │
│                                                 │                    │
│                    ┌────────────────────────────┼────────────┐      │
│                    ▼                            ▼            ▼      │
│             ┌──────────────┐          ┌──────────────┐ ┌─────────┐ │
│             │   Rapport    │          │   CSV        │ │  Email  │ │
│             │   (.txt)     │          │   Export     │ │  Alert  │ │
│             └──────────────┘          └──────────────┘ └─────────┘ │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Stap voor stap

| Stap | Actie | Locatie | Output |
|------|-------|---------|--------|
| 1 | Data ophalen via WFS | NDW → lokaal | GeoJSON |
| 2 | Parsen en aggregeren | lokaal | Per meetpunt meest recente meting |
| 3 | Vergelijken met historie | SQLite database | Veranderingen detecteren |
| 4 | Alerts genereren | lokaal | Stijgingen, dalingen, nieuwe problemen |
| 5 | Rapport genereren | lokaal | .txt en .csv bestanden |
| 6 | Notificatie (optioneel) | lokaal → email | Alert bij significante verandering |

---

## Wat is V85?

**V85 = de snelheid waar 85% van het verkeer onder blijft**

Dit is een internationale standaardmaat voor verkeersveiligheid:

| Situatie | Interpretatie |
|----------|---------------|
| V85 = limiet | 15% rijdt (net) te hard |
| V85 = limiet + 10 | 15% rijdt 10+ km/h te hard → **probleem** |
| V85 = limiet + 20 | 15% rijdt 20+ km/h te hard → **ernstig** |

### Waarom 85%?

De V85-norm stamt uit de jaren '40-'50 (VS). Verkeerskundigen gingen ervan uit dat 85% van de automobilisten "redelijk en voorzichtig" rijdt. De 15% die harder rijdt zijn de uitschieters die handhaving nodig hebben.

### Kritische noot

Sommige verkeerskundigen vinden V85 achterhaald: als je limieten baseert op hoe hard mensen feitelijk rijden, krijg je een cirkelredenering. Nieuwere aanpakken kijken meer naar **veilige snelheid** gegeven de wegomgeving.

---

## Snelle start

### Vereisten

- Python 3.9+
- Geen externe dependencies (gebruikt alleen standaardbibliotheek)

### Installatie

```bash
# Clone repository
git clone https://github.com/henkvaness/snelheidsmonitor-zeeland.git
cd snelheidsmonitor-zeeland

# Draai de monitor
python3 src/snelheid_monitor.py
```

### Output

```
============================================================
SNELHEIDSMONITOR ZEELAND
© 2026 Henk van Ess - www.digitaldigging.org
============================================================

📁 Database initialiseren...
   ✓ Database gereed
📡 Data ophalen van NDW/Zeeland...
   ✓ 3169 records opgehaald
🔍 Data analyseren...
   ✓ 81 meetpunten verwerkt
📊 Veranderingen detecteren...
   ✓ 22 alerts gegenereerd
```

### Automatisch maandelijks draaien (cronjob)

```bash
crontab -e

# Voeg toe (elke 1e van de maand om 9:00):
0 9 1 * * cd /pad/naar/snelheidsmonitor && python3 src/snelheid_monitor.py >> monitor.log 2>&1
```

---

## Email alerts instellen

Open `src/snelheid_monitor.py` en pas de CONFIG aan:

```python
CONFIG = {
    'email_enabled': True,
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'smtp_user': 'jouw@gmail.com',
    'smtp_password': 'app-wachtwoord',  # Niet je gewone wachtwoord!
    'email_to': 'redactie@pzc.nl',
    'email_from': 'jouw@gmail.com',
}
```

**Let op:** Voor Gmail heb je een App-wachtwoord nodig:
Google Account → Beveiliging → 2-stapsverificatie → App-wachtwoorden

---

## Alert drempelwaarden

De tool detecteert automatisch significante veranderingen:

| Alert type | Drempel | Nieuwswaardigheid |
|------------|---------|-------------------|
| 🔴 STIJGING | V85 stijgt met ≥3 km/h | Hoog - potentieel verhaal |
| 🟢 DALING | V85 daalt met ≥5 km/h | Medium - effect van maatregelen? |
| 🟡 NIEUWE PROBLEEMWEG | V85 >10 km/h boven limiet | Medium - nieuwe hotspot |

Aanpassen in CONFIG:

```python
'alert_stijging': 3,                # km/h stijging voor alert
'alert_daling': 5,                  # km/h daling voor alert
'alert_nieuwe_overschrijding': 10,  # km/h boven limiet
```

---

## Vergelijking met provinciale aanpak

### Twee verschillende databronnen

| Aspect | Provinciale top-18 | Deze analyse |
|--------|-------------------|--------------|
| **Databron** | BRON ongevallenregistratie | NDW floating car data |
| **Periode** | 2013-2024 | 2023-2025 |
| **Meting** | Aantal slachtoffers | V85 snelheid |
| **Vraag** | Waar ging het mis? | Waar gaat het straks mis? |
| **Aanpak** | Reactief | Preventief |

### Overlap en verschil

**Wegen met DUBBEL RISICO** (in beide lijsten):
- N286 Poortvlietsedijk, Poortvliet
- N290 Guido Gezellestraat, Terneuzen
- N665 Nieuwe Rijksweg, 's-Heer Arendskerke
- N662 Ritthemsestraat, Ritthem
- N289 Rijksweg, Schore/Kapelle/Krabbendijke

**Wegen ALLEEN in snelheidsdata** (mogelijk over het hoofd gezien):
- N673 Zanddijk, Yerseke (+16 km/h in 60-zone)
- N666 Bernhardweg Oost, 's-Gravenpolder (+16 km/h)
- A256 Deltaweg, Goes (+14 km/h, 440.000 voertuigen/mnd)

---

## Casestudy: Zanddijk Yerseke

De N673 (Zanddijk) bij Yerseke illustreert de mismatch tussen de provinciale aanpak en de snelheidsdata:

| Aspect | Waarde |
|--------|--------|
| Snelheidslimiet | 60 km/h |
| V85 | 75,9 km/h |
| Overschrijding | +16 km/h |
| Gemiddelde snelheid | 67 km/h |
| Verkeersintensiteit | 138.827 voertuigen/maand |
| Op provinciale prioriteitenlijst? | **NEE** |

**Interpretatie:** Op deze 60 km/h weg rijdt meer dan 15% harder dan 76 km/h. De gemiddelde automobilist rijdt 67 km/h - 7 km/h boven de limiet. Met bijna 140.000 voertuigen per maand is dit een drukke weg waar structureel te hard wordt gereden.

---

## Trendanalyse

### Ontwikkeling december 2023 – juli 2025

| Maat | Start | Eind | Trend |
|------|-------|------|-------|
| Gem. overschrijding | +5.0 km/h | +3.4 km/h | ✓ -1.6 km/h |
| % boven limiet | 79% | 77% | ✓ -2% |

### Maar: individuele wegen verslechteren

| Weg | Locatie | V85 start | V85 eind | Trend |
|-----|---------|-----------|----------|-------|
| N286 | Poortvlietsedijk | 90 km/h | 105 km/h | ⚠️ +15 km/h |
| N673 | Zanddijk Yerseke | 75 km/h | 76 km/h | → stabiel hoog |

---

## Journalistieke invalshoeken

### 1. "Poortvlietsedijk: snelheid stijgt, nu wildste weg van Zeeland"
V85 gestegen van 90 naar 105 km/h in 1,5 jaar. 15% rijdt nu 25+ km/h te hard op een 80-weg.

### 2. "Zanddijk Yerseke: 60-zone waar niemand 60 rijdt"
Combinatie van druk verkeer én extreme overschrijding in een lage-snelheidszone.

### 3. "Provincie mist gevaarlijke wegen"
11 wegen met extreme snelheidsoverschrijdingen staan niet op de prioriteitenlijst.

### 4. "Op 78% van Zeeuwse meetpunten rijdt meer dan 15% te hard"
Systemisch probleem, geen incidenten.

---

## Vragen voor gedeputeerde

1. Waarom is de N673 (Zanddijk Yerseke) niet in de top-18 ondanks extreme snelheidscijfers?
2. Worden snelheidsdata (NDW) meegewogen in de prioritering, of alleen ongevallen?
3. Wat is de verklaring voor de stijgende V85 op de Poortvlietsedijk?
4. Is "preventief aanpakken" (waar hard gereden wordt) niet effectiever dan "reactief"?
5. Zijn er plannen voor trajectcontrole op de top-10 hardrijderswegen?

---

## Repository structuur

```
snelheidsmonitor-zeeland/
├── README.md                    # Dit bestand
├── LICENSE                      # CC0 1.0 licentie
├── METHODOLOGY.md               # Uitgebreide methodologie
├── CHANGELOG.md                 # Versiegeschiedenis
│
├── src/
│   └── snelheid_monitor.py      # Hoofdscript
│
├── data/
│   ├── raw/                     # Ruwe brondata
│   │   └── zeeland_snelheid.json
│   ├── processed/               # Verwerkte data
│   │   ├── analyse_per_meetpunt.csv
│   │   ├── vergelijking_pzc_ndw.csv
│   │   └── trend_per_maand.csv
│   └── examples/                # Voorbeeldoutput
│       └── snelheid_rapport_2026-01-21.txt
│
├── docs/
│   ├── methodologie/
│   │   ├── databronnen.md
│   │   ├── v85_uitleg.md
│   │   └── beperkingen.md
│   └── screenshots/
│       └── kaart_preview.png
│
├── outputs/
│   ├── kaart_snelheid_zeeland.html
│   ├── trend_grafiek.html
│   └── rapport_snelheid_zeeland_pzc.docx
│
└── .github/
    └── workflows/
        └── monthly_update.yml   # Automatische maandelijkse update
```

---

## Databronnen

### Primaire bron: NDW via Dataportaal Zeeland

| Aspect | Details |
|--------|---------|
| **Dataset** | Gemiddelde snelheden op Provinciale wegen |
| **Aanbieder** | Provincie Zeeland |
| **Bron** | NDW (Nederlandse Databank Wegverkeer) |
| **Methode** | Floating Car Data (FCD) |
| **URL** | [Dataportaal Zeeland](https://dataportaal.zeeland.nl/dataportaal/srv/dut/catalog.search#/metadata/257bf784-2429-4cb2-924b-4b15d68ecf0c) |
| **API** | WFS service |
| **Licentie** | CC0 1.0 (geen beperkingen) |
| **Update frequentie** | Maandelijks |

### Secundaire bron: PZC artikel

| Aspect | Details |
|--------|---------|
| **Artikel** | "Dit zijn - nu nog - de gevaarlijkste provinciale wegen in Zeeland" |
| **Publicatie** | PZC, 18 april 2025 |
| **Databron** | Provincie Zeeland, ongevallenregistratie |
| **Periode** | 2013-2024 |

---

## Beperkingen en disclaimers

### Databeperkingen

1. **Niet alle wegen gemeten:** Alleen provinciale wegen met meetpunten zijn opgenomen
2. **Floating Car Data:** Gebaseerd op GPS-data van een steekproef voertuigen, niet alle verkeer
3. **Aggregatie:** Data is geaggregeerd per maand, geen real-time inzicht
4. **Geen contextdata:** Geen informatie over wegomstandigheden, weer, wegwerkzaamheden

### Methodologische beperkingen

1. **V85 is een proxy:** Hoge V85 betekent niet automatisch meer ongevallen
2. **Correlatie ≠ causaliteit:** Verband tussen snelheid en ongevallen is complex
3. **Seizoenseffecten:** Zomer vs winter kan invloed hebben op rijgedrag

### Verantwoord gebruik

- **Check altijd de ruwe data** voordat je publiceert
- **Vraag wederhoor** bij de provincie voordat je conclusies trekt
- **Vermeld de beperkingen** in je berichtgeving

---

## Licentie

Dit project is vrijgegeven onder de **CC0 1.0 Universal** licentie.

Dit betekent:
- ✓ Vrij te gebruiken voor elk doel
- ✓ Vrij te kopiëren en verspreiden
- ✓ Vrij aan te passen
- ✓ Geen naamsvermelding vereist (maar wel gewaardeerd)

De onderliggende data (NDW via Provincie Zeeland) is eveneens CC0 gelicenseerd.

---

## Contact & credits

**Auteur:** Henk van Ess
**Website:** [www.digitaldigging.org](https://www.digitaldigging.org)
**Doel:** Data-journalistiek en open source onderzoekstools

### Met dank aan

- Provincie Zeeland voor het openstellen van de data
- NDW voor het verzamelen van de snelheidsdata
- PZC voor de aanleiding tot dit onderzoek

---

## Bijdragen

Bijdragen zijn welkom! Zie [CONTRIBUTING.md](CONTRIBUTING.md) voor richtlijnen.

Suggesties voor uitbreiding:
- Koppeling met BRON ongevallendata
- Visualisatie van trends over tijd
- Vergelijking met andere provincies
- Machine learning voor voorspelling probleemlocaties

---

## Changelog

Zie [CHANGELOG.md](CHANGELOG.md) voor versiegeschiedenis.

**Huidige versie:** 1.0.0 (januari 2026)

---

*"Data alleen verandert niets. Journalistiek die data begrijpelijk maakt, wel."*
