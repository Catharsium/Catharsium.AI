---
name: update-camera-roll
description: "Move the user's phone photos from OneDrive Camera Roll to SynologyDrive Pictures/_Camera Roll, then log blood pressure meter photos in Health/bloeddruk.js and move food/drink photos to Memories/(year)/_Food."
---

# Camera Roll bijwerken

Verplaatst de telefoonfoto's van de gebruiker van OneDrive naar Synology en sorteert ze daarna: bloeddrukmeterfoto's worden verwerkt in `Health/bloeddruk.js` en gepubliceerd naar de artifact "Bloeddruk", foto's van eten en drinken gaan naar `Memories/<jaar>/_Food`, de rest blijft in `_Camera Roll` staan. Communiceer in het Nederlands. Geef geen medisch advies; het gaat alleen om het bijhouden van metingen.

## Locaties
Deze waarden staan in `~/.claude/update-camera-roll.local.md`; een voorbeeld staat naast deze skill. Ontbreekt dat bestand, zoals in een cloudsessie, gebruik dan wat in de opdracht of in je geheugen over de gebruiker staat. Is een waarde dan nog onbekend, vraag er één keer om. Kan dat niet (geplande taak), doe dan niets aan de bestanden of de artifact en meld welke waarde ontbreekt. Raad nooit een pad of slug.

Mappen op de computer van de gebruiker:
- Bron: de OneDrive Camera Roll (bestanden zijn vaak cloud-only, lezen downloadt ze).
- Camera Roll: de map `_Camera Roll` op SynologyDrive
- Memories: map met een submap per jaar
- Health: map met het bloeddruklogboek en de foto's

In device_bash staan gekoppelde mappen onder `$HOME/mnt/`; controleer de namen met `ls $HOME/mnt` of get_device_info. Ontbreekt een van de vier mappen (bv. bij interactief gebruik), vraag ze één keer samen aan met device_request_folder_access.

Bestanden:
- `_Camera Roll/.beoordeeld.txt`: bijhoudlijst (één bestandsnaam per regel) van foto's in `_Camera Roll` die al bekeken zijn en daar blijven staan (geen bloeddruk, geen eten/drinken). Aanmaken als hij ontbreekt.
- `Health/bloeddruk.js`: enige databron voor bloeddruk. Maak geen CSV aan (de pagina exporteert zelf CSV).
- `Health/bloeddruk.html`: laadt bloeddruk.js via `<script src>`. Niet aanpassen.
- `Health/Blood pressure/`: bloeddrukfoto's `JJJJMMDD_HHMMSS.jpg`, lokale tijd Europe/Amsterdam. Negeer de andere submappen van Health.
- Artifact "Bloeddruk" (slug uit de lokale instellingen), met `index.html` (niet aanpassen) en `bloeddruk.js`.

## Veilig verplaatsen (geldt voor elke stap)
- Verplaats met `mv`, of tussen twee gekoppelde mappen met `cp -p` gevolgd door het weghalen van het origineel. Haal een origineel alleen weg nadat je hebt gecontroleerd dat de kopie bestaat en even groot is.
- Overschrijf nooit een bestaand bestand. Staat er al een bestand met dezelfde naam en dezelfde grootte, dan is het al overgezet: alleen het origineel weghalen. Andere grootte: laten staan en melden.
- Verwijder nooit iets anders dan zo'n gecontroleerd origineel.
- Faalt weghalen met 'Operation not permitted', vraag dan één keer device_request_delete_permission aan voor alle bronmappen die het nodig hebben (OneDrive Camera Roll en/of `_Camera Roll`), reason: "Om foto's uit je Camera Roll te verplaatsen in plaats van te kopiëren". Niet toegekend: kopie laten staan, origineel laten staan en in de samenvatting melden welke originelen de gebruiker zelf kan weghalen.

## 1. Van OneDrive naar Synology
1. Lijst met device_bash alleen het hoofdniveau van de OneDrive Camera Roll. Sla verborgen bestanden (`.DS_Store` e.d.) en mappen over, en bestanden die minder dan 5 minuten geleden zijn gewijzigd (mogelijk nog aan het synchroniseren).
2. Verplaats alle overige bestanden (foto's, screenshots en video's) onder dezelfde naam naar `_Camera Roll`, volgens "Veilig verplaatsen".

## 2. Foto's in _Camera Roll beoordelen
1. Te beoordelen: afbeeldingen (`.jpg`, `.jpeg`, `.png`, `.heic`, hoofdletterongevoelig) op het hoofdniveau van `_Camera Roll` die niet in `.beoordeeld.txt` staan. Video's en andere bestanden blijven staan zonder beoordeling.
2. Staat dezelfde naam met dezelfde grootte al in `Health/Blood pressure` of in een `Memories/*/_Food`-map, dan is de foto al eerder verwerkt: het exemplaar in `_Camera Roll` weghalen volgens "Veilig verplaatsen" en niet opnieuw bekijken.
3. Screenshots (naam begint met `Screenshot_`) hoeven niet bekeken te worden: direct in `.beoordeeld.txt`.
4. Stage de rest met device_stage_files (max 20 per keer, `acknowledge_cloud_downloads: true` als de lokale instellingen of de opdracht cloud-downloads toestaan; vraag het anders eerst). Verklein in de container met Pillow (exif_transpose, max 600px; open HEIC met pillow-heif, installeer dat zo nodig) en bekijk ze; een contactvel met de bestandsnaam onder elke miniatuur mag. Bij twijfel groter bekijken.
5. Deel elke foto in:
   - **Bloeddruk**: duidelijk een bloeddrukmeterscherm met de waardes (SYS/DIA/PUL). Ga naar stap 3.
   - **Eten/drinken**: de foto draait om een glas of kop met drinken, of een pan, bord of kom met eten. Ga naar stap 4.
   - **Anders**: laten staan en in `.beoordeeld.txt`.
   - **Twijfel**: laten staan, NIET in `.beoordeeld.txt` (zodat de volgende keer opnieuw gekeken wordt) en melden.

## 3. Bloeddrukfoto's
1. Verplaats elke bloeddrukfoto, ook dubbele opnames, onder dezelfde naam naar `Health/Blood pressure`, volgens "Veilig verplaatsen".
2. Heeft een bloeddrukfoto geen naam in het formaat `JJJJMMDD_HHMMSS`, dan is de meettijd niet te bepalen: laten staan in `_Camera Roll`, niet in `.beoordeeld.txt`, en melden.
3. Werk daarna `bloeddruk.js` bij volgens stap 5. Doe dat bij elke run, ook als er nu geen nieuwe bloeddrukfoto's waren: zo worden foto's die al in Blood pressure staan maar nog niet in bloeddruk.js alsnog opgenomen.

## 4. Eten en drinken
1. Bepaal het jaar waarin de foto is gemaakt: uit de bestandsnaam (`JJJJMMDD_…`); anders uit EXIF `DateTimeOriginal`; anders uit de wijzigingsdatum van het bestand.
2. Verplaats de foto onder dezelfde naam naar `Memories/<jaar>/_Food` (maak die map aan met `mkdir -p` als hij ontbreekt), volgens "Veilig verplaatsen".

## 5. bloeddruk.js aanvullen
Formaat: een commentaarregel, `window.METINGEN = [`, één JSON-object per regel (gescheiden door `,\n`), `];`. Velden in deze volgorde:
```
{"tijdstip": "2026-01-01T12:00:00+01:00", "moment": "middag", "bovendruk": 120, "onderdruk": 80, "hartslag": 60, "bron": "foto", "foto": "20260101_120000.jpg", "opmerking": "meter gaf rustsymbool (te kort stilgezeten)"}
```
bovendruk/onderdruk/hartslag zijn getallen; `opmerking` is `""` als er niets is.

1. Lees bloeddruk.js met Python via device_bash (tekst tussen de eerste `[` en de laatste `]` → `json.loads`) en verzamel de `foto`-waarden.
2. Nieuwe foto's = jpg's in `Health/Blood pressure` die niet als `foto` voorkomen en niet binnen ca. 15 s van een opgenomen foto liggen (dubbele opname van dezelfde meting). Foto's binnen een paar seconden van elkaar zijn één meting: één keer opnemen. Geen nieuwe foto's: sla 5.3–5.6 over en meld dat in één zin.
3. Stage alleen de nieuwe foto's (hergebruik wat in stap 2 al gestaged is), verklein met Pillow (exif_transpose, max 900px) en lees SYS, DIA en PUL af. Valt een cijfer half weg door schittering, zoom in op een uitsnede van het origineel. Nog twijfel: foto overslaan en melden.
4. Per meting:
   - `tijdstip` ALTIJD uit de bestandsnaam, nooit van het meterscherm. ISO met de juiste offset voor Europe/Amsterdam (+01:00 winter, +02:00 zomertijd; reken met zoneinfo).
   - `moment`: "ochtend" vóór 12:00, "middag" 12:00–18:00, "avond" vanaf 18:00.
   - `bron`: "foto"; `foto`: de bestandsnaam.
   - `opmerking`: "meter gaf rustsymbool (te kort stilgezeten)" als het rustsymbool (stoel met weglopend poppetje, naast het OK-manchetsymbool) op het scherm staat; anders "".
5. Schrijf bij met een Python-script via device_bash dat het bestand zelf inleest zoals in 5.1 (typ bestaande inhoud nooit over), de nieuwe metingen toevoegt, alles op tijdstip sorteert en in exact hetzelfde formaat terugschrijft:
   ```python
   out = first_line + "\nwindow.METINGEN = [\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n];\n"
   ```
   `first_line` = de bestaande eerste commentaarregel. Wijzig of verwijder geen bestaande metingen. Controleer daarna dat het bestand parset en dat het aantal metingen met precies het aantal nieuwe is gegroeid.
6. Publiceer: stage `Health/bloeddruk.js` met device_stage_files, roep list_files aan voor de slug en publiceer met publish_files (slug, base_version uit list_files, mode "patch") alleen dit bestand, as `bloeddruk.js`, vanaf het gestagede pad. Raak index.html niet aan en gebruik de oude database van de artifact niet.

## Samenvatting
Kort:
- hoeveel bestanden van OneDrive naar `_Camera Roll` zijn verplaatst (of gekopieerd);
- hoeveel bloeddrukfoto's naar Health zijn gegaan en hoeveel metingen zijn toegevoegd, met de waardes per dag;
- hoeveel foto's naar `_Food` zijn gegaan, per jaar;
- twijfelgevallen en overgeslagen foto's, met bestandsnaam;
- originelen die de gebruiker zelf moet weghalen.
