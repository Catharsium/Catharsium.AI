---
name: bloeddruk-bijwerken
description: "Update the user's blood pressure log: move new meter photos from the OneDrive Camera Roll to Health/Blood pressure, append readings to Health/bloeddruk.js and publish it to the Bloeddruk artifact."
---

# Bloeddruk bijwerken

Verplaatst nieuwe bloeddrukmeterfoto's uit de Camera Roll van de gebruiker naar de Health-map, vult `Health/bloeddruk.js` aan en publiceert die naar de artifact "Bloeddruk". Communiceer in het Nederlands. Geef geen medisch advies; het gaat alleen om het bijhouden van metingen.

## Locaties
Deze waarden staan in `~/.claude/bloeddruk-bijwerken.local.md`; een voorbeeld staat naast deze skill. Ontbreekt dat bestand, zoals in een cloudsessie, gebruik dan wat in de opdracht of in je geheugen over de gebruiker staat. Is een waarde dan nog onbekend, vraag er één keer om. Kan dat niet (geplande taak), doe dan niets aan de bestanden of de artifact en meld welke waarde ontbreekt. Raad nooit een pad of slug.

- Camera Roll: map met telefoonfoto's (OneDrive; vaak cloud-only, staging downloadt).
- Health: map met het logboek en de foto's
- In device_bash staan gekoppelde mappen onder `$HOME/mnt/` (Health = `$HOME/mnt/Health`); controleer de namen met get_device_info. Zijn de mappen niet gekoppeld (bv. interactief gebruik), vraag ze één keer aan met device_request_folder_access.

In Health:
- `bloeddruk.js`: enige databron. Maak geen CSV aan (de pagina exporteert zelf CSV).
- `bloeddruk.html`: laadt bloeddruk.js via `<script src>`. Niet aanpassen.
- `Blood pressure/`: foto's `JJJJMMDD_HHMMSS.jpg`, lokale tijd Europe/Amsterdam. Negeer `Medication/`.
- `.camera-roll-gecontroleerd.txt`: bijhoudlijst (één bestandsnaam per regel) van Camera Roll-foto's die al bekeken zijn en GEEN meting tonen. Aanmaken als hij ontbreekt.
- Artifact "Bloeddruk" (slug uit de lokale instellingen), met `index.html` (niet aanpassen) en `bloeddruk.js`.

## A. Foto's uit de Camera Roll halen
1. Lijst met device_bash alleen het hoofdniveau van de Camera Roll: namen `JJJJMMDD_HHMMSS.jpg`/`.jpeg` (hoofdletterongevoelig), minus namen uit de bijhoudlijst. Sla al het andere over.
2. Staat de naam al in Blood pressure, dan is hij al overgezet: niet opnieuw bekijken, alleen het origineel weghalen volgens A5.
3. Stage de rest met device_stage_files (max 20 per keer, `acknowledge_cloud_downloads: true` als de lokale instellingen of de opdracht cloud-downloads toestaan; vraag het anders eerst). Verklein in de container met Pillow (exif_transpose, max 600px) en bekijk ze; een contactvel met de bestandsnaam onder elke miniatuur mag. Bij twijfel groter bekijken.
4. Bloeddrukfoto = duidelijk een meterscherm met de waardes (SYS/DIA/PUL). Andere foto's: laten staan en in de bijhoudlijst. Twijfel: laten staan, NIET in de bijhoudlijst, melden.
5. Verplaats elke bloeddrukfoto, ook dubbele opnames, met `mv` naar Blood pressure onder dezelfde naam; overschrijf nooit een bestaand bestand. Faalt verplaatsen of weghalen met 'Operation not permitted', vraag dan één keer device_request_delete_permission aan voor de Camera Roll-map (reason: "Om bloeddrukfoto's uit je Camera Roll naar je Health-map te verplaatsen"). Niet toegekend: `cp -p` naar Blood pressure, origineel laten staan en melden welke originelen de gebruiker zelf kan weghalen. Verwijder nooit iets anders dan een origineel waarvan je hebt gecontroleerd dat de kopie in Blood pressure even groot is.

## B. bloeddruk.js aanvullen
Formaat: een commentaarregel, `window.METINGEN = [`, één JSON-object per regel (gescheiden door `,\n`), `];`. Velden in deze volgorde:
```
{"tijdstip": "2026-01-01T12:00:00+01:00", "moment": "middag", "bovendruk": 120, "onderdruk": 80, "hartslag": 60, "bron": "foto", "foto": "20260101_120000.jpg", "opmerking": "meter gaf rustsymbool (te kort stilgezeten)"}
```
bovendruk/onderdruk/hartslag zijn getallen; `opmerking` is `""` als er niets is.

1. Lees bloeddruk.js met Python via device_bash (tekst tussen de eerste `[` en de laatste `]` → `json.loads`) en verzamel de `foto`-waarden.
2. Nieuwe foto's = jpg's in Blood pressure die niet als `foto` voorkomen en niet binnen ca. 15 s van een opgenomen foto liggen (dubbele opname van dezelfde meting). Foto's binnen een paar seconden van elkaar zijn één meting: één keer opnemen. Geen nieuwe foto's: sla B3–B6 over en meld dat in één zin.
3. Stage alleen de nieuwe foto's (hergebruik wat in A al gestaged is), verklein met Pillow (exif_transpose, max 900px) en lees SYS, DIA en PUL af. Valt een cijfer half weg door schittering, zoom in op een uitsnede van het origineel. Nog twijfel: foto overslaan en melden.
4. Per meting:
   - `tijdstip` ALTIJD uit de bestandsnaam, nooit van het meterscherm. ISO met de juiste offset voor Europe/Amsterdam (+01:00 winter, +02:00 zomertijd; reken met zoneinfo).
   - `moment`: "ochtend" vóór 12:00, "middag" 12:00–18:00, "avond" vanaf 18:00.
   - `bron`: "foto"; `foto`: de bestandsnaam.
   - `opmerking`: "meter gaf rustsymbool (te kort stilgezeten)" als het rustsymbool (stoel met weglopend poppetje, naast het OK-manchetsymbool) op het scherm staat; anders "".
5. Schrijf bij met een Python-script via device_bash dat het bestand zelf inleest zoals in B1 (typ bestaande inhoud nooit over), de nieuwe metingen toevoegt, alles op tijdstip sorteert en in exact hetzelfde formaat terugschrijft:
   ```python
   out = first_line + "\nwindow.METINGEN = [\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n];\n"
   ```
   `first_line` = de bestaande eerste commentaarregel. Wijzig of verwijder geen bestaande metingen. Controleer daarna dat het bestand parset en dat het aantal metingen met precies het aantal nieuwe is gegroeid.
6. Publiceer: stage `Health/bloeddruk.js` met device_stage_files, roep list_files aan voor de slug en publiceer met publish_files (slug, base_version uit list_files, mode "patch") alleen dit bestand, as `bloeddruk.js`, vanaf het gestagede pad. Raak index.html niet aan en gebruik de oude database van de artifact niet.

## Samenvatting
Kort: hoeveel foto's uit de Camera Roll verplaatst (of gekopieerd), hoeveel metingen toegevoegd, de waardes per dag, overgeslagen of twijfelachtige foto's, en originelen die de gebruiker zelf moet weghalen.
