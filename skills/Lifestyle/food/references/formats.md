# Formats of the input files

## Product: `product product.json`

One object or a list. The script fills `per`, `per100` and the serving size from `text`.

```json
{"id": "wi471004", "name": "AH Cornflakes", "aliases": ["cornflakes"], "source": "ah.nl",
 "url": "https://www.ah.nl/producten/product/wi471004",
 "text": "Portiegrootte: 40 gram\nPer 100 Gram\nEnergie 1.627 kJ (384 kcal)\nVet 1,1 g\n..."}
```

- `id`: `wi…` for ah.nl, otherwise `source:name` in lower case, such as `nevo:ei-gekookt`, `jumbo:pindakaas`, `thuis:soep-moeder`.
- Without a table, give `per` (`"g"` or `"ml"`) and `per100` with `kcal, fat, saturated, carbs, sugars, fiber, protein, salt` in grams. Unknown is `null`. Labels that give sodium: salt = sodium × 2.5.
- `measures`: `{"glas": 200, "plak": 20, "stuk": 120, "teen": 4}` in the unit of the product. The serving size on the page is stored as `portie`.
- `density`: grams per ml, for conversion between g and ml.
- `estimate`: `true` if the values are an estimate.
- For a product that exists in this year, sending only `id` with `measures` or `aliases` adds to it.
- `--year` saves for another year, for a meal logged afterwards in January for December.

## Recipe: `recipe_pdf.py make recept.json`

```json
{"title": "Cornflakes met melk", "category": "Breakfast", "portions": 1,
 "intro": "in een grote pul van 600 ml. Klaar in 2 minuten.", "prices_from": "2026-12-16",
 "ingredients": [
  {"id": "wi471004", "name": "AH Cornflakes", "pack": "500 g", "need": "60 g", "price": 1.99, "left_note": "maanden houdbaar"},
  {"id": "wi200486", "name": "De Zaanse Hoeve Halfvolle melk", "pack": "2 l", "need": "450 ml", "price": 1.57, "est": true}],
 "stock": ["1 theelepel honing"],
 "notes": ["Vrije regel onder de boodschappen."],
 "spices": [{"name": "Gemalen komijn", "amount": "1 theelepel", "grams": 2, "step": 1}],
 "sections": [{"title": "Bereiding", "steps": ["Doe de cornflakes in de pul.", "Vul aan met melk."], "after": ["Regel na de stappen."]},
              {"title": "Groente erbij", "text": ["Tekst."], "bullets": ["[Kachumber](Kachumber.pdf)"]}]}
```

- The text at the top becomes `Voor N porties, <intro>`, followed by the costs, which the script calculates.
- `title` is also the file name. Start it with the word he uses ("cornflakes", "preitaart"): without an amount, that word then finds the recipe instead of the product.
- `ingredients`: ah.nl products only. `need` starts with a weight, volume or number; an extra count may follow, as in `"450 g, 10 plakjes"`. `packs` is the number of packs to buy, `price` is per pack. `est` marks an estimated amount. If `pack` and `need` have different units, give `share` (used part of the purchase, 0 to 1) and `left`.
- `stock`: things not from ah.nl or always in the house, one per line with an amount. Each needs a product with that name or alias in the nutrition file; water does not.
- `stock`, `notes`, `spices`, `spice_notes` and within a section `text`, `steps`, `bullets` and `after` are optional. Links to a recipe in the same folder: `[Naam](Naam.pdf)`.

## Meal: `check eten.json` and `log eten.json`

One object or a list.

```json
[{"what": "cornflakes", "date": "2026-12-16", "time": "08:10", "meal": "ontbijt"},
 {"what": "Preitaart", "whole": 0.5},
 {"what": "chicken madras", "portions": 1.5, "meal": "avondeten"},
 {"what": "melk", "kind": "product", "amount": 1, "unit": "glas"},
 {"what": "Cornflakes met melk", "change": [{"p": "wi1525", "amount": 300, "unit": "ml"}]},
 {"what": "Broodje van het station", "items": [{"p": "nevo:broodje-wit", "amount": 1, "unit": "stuk", "est": true}]}]
```

- `what` must lead to exactly one result; otherwise add `kind` (`recipe`, `product`) or use `id` from `find`.
- For a recipe: `portions` (of the PDF, default 1) or `whole` (part of the whole dish).
- `meal`: `ontbijt`, `lunch`, `avondeten` or `tussendoor`. `date`, `time`, `meal` and `note` are optional.
- `change` gives the amount really eaten of that product in this line, 0 for none. It can also add a product.

`missing` can contain: `product` (no values yet), `measure` (store the weight of that unit), `amount`, `choice` (several matches), `unknown`, `portions` (the PDF has no number of portions) and `recipe_line` (a line in the PDF without a usable amount; read the PDF and log with `items`).

## Stored files

Each is a comment line, an assignment and one record per line: `window.NUTRITION["2026"]` in `nutrition-2026.js` and `window.FOOD_LOG["2026-W51"]` in `food-log-2026-W51.js`. Weeks are ISO weeks, so 1 January 2027 is in `2026-W53`. A page can load them with `<script src>`. In the log, `p` is the product, `n` the amount and `u` its unit; `est` marks an estimated amount.
