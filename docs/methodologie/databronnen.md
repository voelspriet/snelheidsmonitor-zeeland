# Databronnen

## Primaire bron: NDW via Dataportaal Zeeland

### Dataset informatie

| Veld | Waarde |
|------|--------|
| **Naam** | Gemiddelde snelheden op Provinciale wegen |
| **Alternatieve naam** | Gemiddelde snelheid en V85 |
| **Aanbieder** | Provincie Zeeland |
| **Oorspronkelijke bron** | NDW (Nederlandse Databank Wegverkeer) |
| **Methode** | Floating Car Data (FCD) |
| **Licentie** | CC0 1.0 Universal |
| **Update frequentie** | Maandelijks |

### Toegang

**Metadata:**
https://dataportaal.zeeland.nl/dataportaal/srv/dut/catalog.search#/metadata/257bf784-2429-4cb2-924b-4b15d68ecf0c

**WFS Service:**
```
https://opengeodata.zeeland.nl/geoserver/Verkeer/wfs
```

**Voorbeeld API call:**
```
https://opengeodata.zeeland.nl/geoserver/Verkeer/wfs
  ?service=WFS
  &version=2.0.0
  &request=GetFeature
  &typeName=Verkeer:geocst_vrktelv85vln
  &outputFormat=application/json
```

### Data inhoud

De dataset bevat netwerkdekkende snelheidsgegevens van provinciale wegen in Zeeland:

- **V85/S85**: de snelheid waar 85% van het verkeer zich aan houdt
- **V90**: de snelheid waar 90% van het verkeer zich aan houdt
- **Gemiddelde snelheid**: rekenkundig gemiddelde
- **Intensiteit**: aantal voertuigen per meetperiode
- **SPI**: aandeel verkeer binnen de snelheidslimiet (sinds 2022)

De gegevens zijn gekoppeld aan het Nationaal Wegen Bestand (NWB).

### Kwaliteit en kalibratie

NDW kalibreert de jaarlijkse FCD-gegevens met meetlusgegevens om te corrigeren voor:
- Veranderingen in voertuigvlootsamenstelling
- Dekkingsgraad per wegtype
- Seizoensvariaties

---

## Secundaire bron: PZC artikel

### Artikel informatie

| Veld | Waarde |
|------|--------|
| **Titel** | Dit zijn - nu nog - de gevaarlijkste provinciale wegen in Zeeland |
| **Publicatie** | PZC (Provinciale Zeeuwse Courant) |
| **Datum** | 18 april 2025 |
| **Auteur** | Rolf Bosboom |
| **URL** | https://www.pzc.nl/zeeuws-nieuws/dit-zijn-nu-nog-de-gevaarlijkste-provinciale-wegen-in-zeeland~aecefda2/ |

### Inhoud

Het artikel beschrijft de 18 provinciale wegen die de Provincie Zeeland heeft aangemerkt als "gevaarlijkst", gebaseerd op:
- Ongevallenregistratie sinds 2013
- 9 doden en 96 (zwaar)gewonden op deze trajecten
- Budget: 3 miljoen euro per jaar vanaf 2027

### Top-18 wegen uit artikel

**Zuid-Beveland (7):**
- N665: 's-Heer Arendskerke–Lewedorp
- N289: Smokkelhoek Kapelle
- N664: Wissekerke-Eindewege
- N665: Heinkenszand-Zwaakse Weel
- N670: Kapelle-Yerseke
- N289: Krabbendijke-Oostdijk
- N289: Rilland-Krabbendijke
- Kruispunt Oesterdam

**Walcheren (4):**
- N287: Serooskerke-Domburg
- N663: Middelburg-Veere
- N662: Oost-Souburg-Ritthem
- N665: Langeweg Arnemuiden

**Schouwen-Duiveland (2):**
- N655: Zierikzee-Delingsdijk
- N654: Zierikzee-Schuddebeurs

**Zeeuws-Vlaanderen (2):**
- N686: Tractaatweg-Axel
- N290: Zaamslagveer-Terhole

**Tholen (2):**
- N286: ten oosten van Poortvliet
- N286: Sint-Maartensdijk-Stavenisse

---

## Gegevenswoordenboek

Voor definities van termen zie:
https://ipo.begrippenxl.nl/nl/
