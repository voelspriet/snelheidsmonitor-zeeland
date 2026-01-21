# Methodologie

Dit document beschrijft de methodologie achter de Snelheidsmonitor Zeeland, inclusief databronnen, verwerkingsstappen, en interpretatierichtlijnen.

---

## Inhoudsopgave

1. [Databron: NDW Floating Car Data](#databron-ndw-floating-car-data)
2. [Technische specificaties](#technische-specificaties)
3. [Data-attributen](#data-attributen)
4. [V85 en V90 uitgelegd](#v85-en-v90-uitgelegd)
5. [Verwerkingsstappen](#verwerkingsstappen)
6. [Alertlogica](#alertlogica)
7. [Vergelijking met provinciale data](#vergelijking-met-provinciale-data)
8. [Beperkingen en kanttekeningen](#beperkingen-en-kanttekeningen)
9. [Reproduceerbaarheid](#reproduceerbaarheid)

---

## Databron: NDW Floating Car Data

### Wat is NDW?

De **Nederlandse Databank Wegverkeer (NDW)** is een samenwerkingsverband van wegbeheerders in Nederland. NDW verzamelt, bewerkt en distribueert verkeersdata van het Nederlandse wegennet.

### Wat is Floating Car Data (FCD)?

Floating Car Data is verkeersinformatie verzameld via GPS-systemen in voertuigen:

```
┌─────────────────────────────────────────────────────────────────┐
│                    FLOATING CAR DATA                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────┐    ┌─────┐    ┌─────┐    ┌─────┐                     │
│   │ GPS │    │ GPS │    │ GPS │    │ GPS │    ...               │
│   │ Auto│    │ Auto│    │ Vracht   │ Bus │                     │
│   └──┬──┘    └──┬──┘    └──┬──┘    └──┬──┘                     │
│      │          │          │          │                         │
│      └──────────┴──────────┴──────────┘                         │
│                      │                                           │
│                      ▼                                           │
│              ┌──────────────┐                                   │
│              │   NDW        │                                   │
│              │   Verwerking │                                   │
│              └──────────────┘                                   │
│                      │                                           │
│                      ▼                                           │
│              ┌──────────────┐                                   │
│              │   Snelheids- │                                   │
│              │   statistiek │                                   │
│              └──────────────┘                                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Bronnen van FCD

NDW ontvangt FCD van onder andere:
- TomTom navigatiesystemen
- HERE Technologies
- Fleetmanagement systemen
- Connected cars

### Kalibratie

De FCD wordt gekalibreerd met meetlusgegevens om te corrigeren voor:
- Samenstelling voertuigvloot (auto's vs vrachtwagens)
- Dekkingsgraad per wegtype
- Seizoensvariaties

---

## Technische specificaties

### API Endpoint

```
https://opengeodata.zeeland.nl/geoserver/Verkeer/wfs
  ?service=WFS
  &version=2.0.0
  &request=GetFeature
  &typeName=Verkeer:geocst_vrktelv85vln
  &outputFormat=application/json
```

### Coördinatenstelsel

- **Bron:** EPSG:28992 (Rijksdriehoekstelsel / Amersfoort)
- **Conversie naar:** WGS84 (lat/lon) voor kaartweergave

### Conversieformule RD → WGS84

```python
def rd_to_wgs84(x, y):
    """
    Converteer Rijksdriehoekscoördinaten naar WGS84.
    Gebaseerd op officiële RDNAPTRANS formules.
    """
    x0 = 155000.0  # Referentiepunt Amersfoort
    y0 = 463000.0

    dx = (x - x0) * 1e-5
    dy = (y - y0) * 1e-5

    lat = 52.15517440 + (
        3235.65389 * dy +
        -32.58297 * dx * dx +
        -0.24750 * dy * dy +
        # ... (verdere termen)
    ) / 3600.0

    lon = 5.38720621 + (
        5260.52916 * dx +
        105.94684 * dx * dy +
        # ... (verdere termen)
    ) / 3600.0

    return lat, lon
```

---

## Data-attributen

### Beschikbare velden

| Veld | Type | Beschrijving | Voorbeeld |
|------|------|--------------|-----------|
| `wegnr` | string | Wegnummer | "N286" |
| `straatnaam` | string | Straatnaam ter plaatse | "Poortvlietsedijk" |
| `woonplaats` | string | Dichtstbijzijnde woonplaats | "Poortvliet" |
| `hm` | string | Hectometerpaaltje | "18,10" |
| `max_snelheid` | string | Snelheidslimiet in km/h | "80" |
| `gemiddelde_snelheid` | float | Gemiddelde snelheid | 87.1 |
| `v85` | float | V85 snelheid | 105.1 |
| `v90` | float | V90 snelheid | 108 |
| `intensiteit` | integer | Aantal voertuigen/maand | 22080 |
| `datum` | datetime | Meetperiode | "2025-07-31" |
| `meetapparatuur` | string | Type meting | "lussen" / "FCD" |

### Data dictionary

```
┌─────────────────────────────────────────────────────────────────┐
│                     DATA DICTIONARY                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  max_snelheid        De wettelijke snelheidslimiet ter plaatse  │
│                      Bron: Nationaal Wegen Bestand (NWB)         │
│                                                                  │
│  gemiddelde_snelheid De rekenkundige gemiddelde snelheid van    │
│                      alle gemeten voertuigen in de periode       │
│                                                                  │
│  v85                 De snelheid waar 85% van het verkeer       │
│                      onder blijft (85e percentiel)               │
│                                                                  │
│  v90                 De snelheid waar 90% van het verkeer       │
│                      onder blijft (90e percentiel)               │
│                                                                  │
│  intensiteit         Totaal aantal voertuigen gemeten in de     │
│                      meetperiode (meestal 1 maand)               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## V85 en V90 uitgelegd

### Definitie

**V85** (of P85) is het 85e percentiel van de snelheidsverdeling:
- 85% van het verkeer rijdt langzamer dan V85
- 15% van het verkeer rijdt sneller dan V85

**V90** is het 90e percentiel:
- 90% van het verkeer rijdt langzamer dan V90
- 10% van het verkeer rijdt sneller dan V90

### Visualisatie

```
                    Snelheidsverdeling

    Aantal
    voertuigen
        │           ╭─────╮
        │          ╱       ╲
        │         ╱         ╲
        │        ╱           ╲
        │       ╱             ╲
        │      ╱               ╲
        │     ╱                 ╲
        │    ╱                   ╲
        │   ╱                     ╲────
        └───┴──────────┴─────┴─────────▶ Snelheid
                      V85   V90
                       │     │
                       │     └── 10% rijdt harder
                       └── 15% rijdt harder
```

### Historische context

De V85-norm ontstond in de jaren 1940-1950 in de Verenigde Staten. Verkeerskundigen David Solomon en anderen onderzochten de relatie tussen snelheid en ongevallen.

**Aanname:** 85% van de automobilisten rijdt "redelijk en voorzichtig" - zij kiezen een snelheid die past bij de wegomstandigheden. De 15% die harder rijdt zijn de uitschieters.

**Toepassing:**
- Wegontwerp: wegen worden ontworpen voor V85-snelheid
- Limietbepaling: limiet zou niet ver onder V85 moeten liggen
- Handhaving: focus op de 15% snelste rijders

### Kritiek op V85

1. **Cirkelredenering:** Als limieten gebaseerd worden op V85, en mensen rijden harder, stijgt V85, en zou de limiet omhoog moeten. Dit leidt tot steeds hogere snelheden.

2. **Geen rekening met kwetsbaren:** V85 is gebaseerd op wat automobilisten doen, niet op wat veilig is voor fietsers en voetgangers.

3. **Context-onafhankelijk:** V85 houdt geen rekening met specifieke risico's (scholen, kruispunten, bochten).

---

## Verwerkingsstappen

### Stap 1: Data ophalen

```python
response = urlopen(WFS_URL, timeout=60, context=ssl_context)
data = json.loads(response.read().decode('utf-8'))
```

### Stap 2: Groeperen per locatie

Eén meetpunt kan meerdere metingen hebben (per maand). We groeperen op locatie-ID:

```python
locaties = defaultdict(list)
for feature in data['features']:
    locatie_id = feature['properties'].get('id')
    locaties[locatie_id].append(feature['properties'])
```

### Stap 3: Meest recente meting selecteren

Per locatie selecteren we de meest recente meting:

```python
metingen_sorted = sorted(metingen, key=lambda x: x.get('datum'), reverse=True)
laatste = metingen_sorted[0]
```

### Stap 4: Overschrijding berekenen

```python
limiet = int(float(laatste.get('max_snelheid', 0)))
v85 = laatste.get('v85')
overschrijding = v85 - limiet
```

### Stap 5: Vergelijken met historie

```python
vorige = get_vorige_meting(database, locatie_id)
if vorige:
    verschil = v85 - vorige['v85']
```

### Stap 6: Alerts genereren

```python
if verschil >= 3:  # km/h stijging
    alerts.append({
        'type': 'STIJGING',
        'beschrijving': f'V85 steeg van {vorige} naar {v85}'
    })
```

---

## Alertlogica

### Alert types

| Type | Trigger | Drempel | Prioriteit |
|------|---------|---------|------------|
| STIJGING | V85 stijgt t.o.v. vorige meting | ≥3 km/h | Hoog |
| DALING | V85 daalt t.o.v. vorige meting | ≥5 km/h | Medium |
| NIEUWE_PROBLEEMWEG | Nieuwe locatie met hoge overschrijding | ≥10 km/h boven limiet | Medium |

### Flowchart

```
┌─────────────────┐
│ Nieuwe meting   │
└────────┬────────┘
         │
         ▼
    ┌────────────┐
    │ Bestaat    │ Nee   ┌──────────────────┐
    │ vorige     │──────▶│ Overschrijding   │
    │ meting?    │       │ ≥10 km/h?        │
    └────────────┘       └────────┬─────────┘
         │ Ja                     │
         ▼                        │ Ja
    ┌────────────┐               ▼
    │ Bereken    │       ┌──────────────────┐
    │ verschil   │       │ Alert:           │
    └────────────┘       │ NIEUWE_PROBLEEMWEG│
         │               └──────────────────┘
         ▼
    ┌────────────┐
    │ Verschil   │ Ja    ┌──────────────────┐
    │ ≥3 km/h?   │──────▶│ Alert: STIJGING  │
    └────────────┘       └──────────────────┘
         │ Nee
         ▼
    ┌────────────┐
    │ Verschil   │ Ja    ┌──────────────────┐
    │ ≤-5 km/h?  │──────▶│ Alert: DALING    │
    └────────────┘       └──────────────────┘
         │ Nee
         ▼
    ┌────────────┐
    │ Geen alert │
    └────────────┘
```

---

## Vergelijking met provinciale data

### Methodologische verschillen

| Aspect | Provinciale analyse | Deze analyse |
|--------|---------------------|--------------|
| **Databron** | BRON ongevallenregistratie | NDW floating car data |
| **Meetmethode** | Politieregistratie | GPS-tracking |
| **Indicator** | Doden + gewonden | V85 snelheid |
| **Periode** | 2013-2024 (11 jaar) | 2023-2025 (2 jaar) |
| **Aggregatie** | Per wegtraject | Per meetpunt |
| **Update** | Eenmalig | Maandelijks |

### Waarom beide complementair zijn

**Ongevallendata vertelt:**
- Waar het mis ging
- Hoe ernstig (doden/gewonden)
- Objectief meetbaar

**Snelheidsdata vertelt:**
- Waar het mis kan gaan
- Hoe structureel het probleem is
- Actuele situatie

### Matching methodologie

Om wegen te vergelijken gebruiken we:

```python
# PZC top-18 wegen (uit artikel april 2025)
pzc_gevaarlijk = {
    'N665': ['s-Heer Arendskerke-Lewedorp', ...],
    'N289': ['Smokkelhoek Kapelle', ...],
    # ...
}

# Match op wegnummer
for meting in snelheidsdata:
    if meting['wegnr'] in pzc_gevaarlijk:
        meting['in_pzc_top18'] = True
```

---

## Beperkingen en kanttekeningen

### Data-beperkingen

1. **Steekproef, niet populatie**
   - FCD is gebaseerd op een steekproef voertuigen met GPS
   - Niet representatief voor alle verkeer (bijv. oudere auto's ondervertegenwoordigd)

2. **Geen real-time data**
   - Data is geaggregeerd per maand
   - Geen inzicht in piekmomenten (spits, weekend)

3. **Beperkte dekking**
   - Alleen provinciale wegen met meetpunten
   - Niet alle wegvakken zijn gedekt

4. **Geen context**
   - Geen info over wegwerkzaamheden
   - Geen weerdata
   - Geen info over tijdelijke snelheidslimieten

### Methodologische beperkingen

1. **V85 is een proxy**
   - Hoge V85 ≠ automatisch meer ongevallen
   - Andere factoren (bochten, kruispunten) spelen ook rol

2. **Correlatie ≠ causaliteit**
   - Verband snelheid-ongevallen is complex
   - Confounders mogelijk (drukte, wegtype)

3. **Seizoenseffecten**
   - Zomer: meer verkeer, andere samenstelling
   - Winter: lagere snelheden door weer

### Interpretatie-richtlijnen

| Situatie | Interpretatie | Zekerheid |
|----------|---------------|-----------|
| V85 +25 km/h boven limiet | Ernstig structureel probleem | Hoog |
| V85 +10-15 km/h boven limiet | Duidelijk probleem | Hoog |
| V85 +5-10 km/h boven limiet | Matig probleem | Medium |
| V85 +0-5 km/h boven limiet | Licht probleem | Medium |
| V85 stijgt met +5 km/h | Mogelijke verslechtering | Medium |
| V85 daalt met -5 km/h | Mogelijke verbetering | Medium |

---

## Reproduceerbaarheid

### Hoe deze analyse te reproduceren

1. **Clone repository**
   ```bash
   git clone https://github.com/henkvaness/snelheidsmonitor-zeeland.git
   ```

2. **Draai script**
   ```bash
   python3 src/snelheid_monitor.py
   ```

3. **Vergelijk output**
   - Check `outputs/` map voor vergelijkbare rapporten
   - Database bevat historische data voor trendanalyse

### Data archivering

Ruwe brondata is gearchiveerd in `data/raw/` met timestamp voor reproduceerbaarheid:

```
data/raw/
├── zeeland_snelheid_2026-01-21.json
├── zeeland_snelheid_2025-12-01.json
└── ...
```

### Versiebeheer

Alle code en configuratie staat onder Git versiebeheer. Elke significante wijziging is gedocumenteerd in CHANGELOG.md.

---

## Referenties

1. NDW - Nederlandse Databank Wegverkeer. https://www.ndw.nu/
2. Dataportaal Zeeland. https://dataportaal.zeeland.nl/
3. Solomon, D. (1964). "Accidents on Main Rural Highways Related to Speed, Driver and Vehicle." U.S. Department of Commerce.
4. SWOV (2012). "De relatie tussen snelheid en ongevallen." SWOV-factsheet.
5. PZC (2025). "Dit zijn - nu nog - de gevaarlijkste provinciale wegen in Zeeland."

---

*Document versie: 1.0 | Laatst bijgewerkt: januari 2026*
