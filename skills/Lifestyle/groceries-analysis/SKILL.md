---
name: groceries-analysis
description: Analyses what the user bought at Albert Heijn (ah.nl, "Eerder gekocht" and past orders) to learn usual products, pack sizes and how fast things are used, for the groceries skill. Use when the user asks to learn from or update AH purchases, asks what they buy often or spend on something, wonders whether a bigger pack pays off, or after an order. Not for adding things to the basket (groceries).
---

# Groceries analysis

Turn past AH purchases into figures and preferences that the `groceries` skill uses, so that it asks less and chooses better. Answer in Dutch.

Files are in `_Groceries` in the user's `Cooking` folder. The `groceries` skill says how to find that folder. This skill writes `history.json` with `scripts/analyse.py`. It may extend `products.json` and `preferences.json`, with the `family` and `answer` commands of `scripts/groceries.py` in the `groceries` skill. In a cloud session, stage the files to `/mnt/user-data/outputs/Cooking/_Groceries`, work there and write back what changed, with the staged `mtimeMs` as `expectedMtimeMs`.

## Collect

1. Read `history.json` (if present) for `updated`. Only fetch orders that are newer, with a week of overlap. The script ignores purchases it already has. The first time, read everything the site shows.
2. Open `https://www.ah.nl/mijnbestellingen` in the built-in browser. If the login page appears, the user signs in; it has a captcha. Never type the password.
3. Collect the orders with the snippets in `references/ah-orders.md`. Read only. Do not press "Wijzigen", "Annuleren", "Bestel dit opnieuw" or "Voeg alles toe".
4. Include the order that still has to be delivered, with its delivery date. The script keeps future dates apart as `incoming`, so `groceries` knows what is on its way.

Write the purchases to a temporary file:

```json
[{"order": "unique id or date", "date": "2026-11-18", "id": "wi197585", "name": "AH Basmatirijst", "size": "1 kilogram", "qty": 1, "price": null, "channel": "online"}]
```

Compare the number of lines per order with the site before you go on. Never guess a date or quantity. Leave out things that are not groceries, such as towels. Do not store addresses, payment details or order totals.

What the site does not show: purchases in the store, prices paid at the time (the order page shows today's price) and orders older than about half a year. `https://www.ah.nl/producten/eerder-gekocht` lists products without dates; use it at most for preferences.

## Analyse

Run `analyse.py merge --cooking DIR purchases.json`. It returns per family the use per day, interval, last purchase and the mix of products. Use per day is only given from three purchase days over at least two weeks; below that it would be a guess.

Products under `without_family` that he bought at least twice get a family in `products.json` (format in the `groceries` skill). Look up the other sizes, because comparing sizes is the point. Then run `analyse.py report` again.

## Learn

Look for:

- **Variant.** He nearly always picks the same brand, organic or fat percentage. Put that product and its sizes in `products`; move the rest to `other`.
- **Size.** He buys small packs often while a bigger one keeps and is cheaper. Work out the saving per year from the use per day.
- **Too big.** Long gaps after a big fresh pack may mean waste, but only he knows. Ask.
- **Always in stock.** Spices, oil and the like that he bought before.
- **Channel.** Whether he orders online or shops in the store. Save with `answer channel '"online"'` or `'"winkel"'`; it decides whether store-only products count.

Save what the figures clearly show with `answer ... --source aankopen`, for example `answer families.gele\ uien.avoid '["wi189479"]'`. An earlier answer from him always wins over purchases. If they conflict, ask.

Ask only what neither the purchases, the stored answers nor ah.nl can tell. There is no maximum, but put the questions together, each with a recommendation.

## Report

Start with what changes for the next groceries: new preferences and which bigger packs now pay off, with the saving in euros per year. Then what stood out. Say how many purchases over which period it is based on, and what could not be read.
