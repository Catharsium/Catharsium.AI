---
name: unslop
description: >-
  Remove AI writing patterns from prose, in English or Dutch. Use for docs, READMEs, blog posts,
  any non-code text that should sound human. Triggers: "unslop", "humanize", "make this sound human",
  "clean up this writing", "edit for voice", "de-AI this text", "maak dit menselijker",
  "haal de AI-toon eruit", "herschrijf dit natuurlijker".
author: Lauren Tan (poteto), Dutch additions by Thierry Brachthuizer
source: https://github.com/poteto/noodle/blob/main/.agents/skills/unslop/SKILL.md (MIT)
---

# Unslop

Edit text to remove AI patterns and add human voice. Work in the language of the text. Each word
list has English examples first and Dutch equivalents after "NL:". Use the list that matches the text.

## Process

1. Scan for the patterns below
2. Rewrite — preserve meaning, match intended tone
3. Add soul (see next section)
4. Self-audit: "What makes this obviously AI generated?" Fix remaining tells.

## Adding soul

Removing patterns is half the job. Sterile, voiceless writing is just as obvious.

- **Have opinions.** React to facts instead of neutrally listing pros and cons.
- **Vary rhythm.** Short sentences. Then longer ones that take their time. Mix it up.
- **Acknowledge complexity.** "Impressive but also kind of unsettling" beats "impressive."
- **Use "I" when it fits.** First person isn't unprofessional.
- **Let some mess in.** Perfect structure feels algorithmic.
- **Be specific.** Not "this is concerning" but "there's something unsettling about agents churning away at 3am."

## Patterns to detect and fix

### Content

1. **Significance inflation** — "pivotal moment", "testament to", "evolving landscape", "setting the stage for", "indelible mark", "deeply rooted". NL: "cruciaal moment", "een bewijs van", "het veranderende landschap", "de basis leggen voor", "een blijvende indruk", "diep geworteld". Cut puffery, state what happened.
2. **Notability name-dropping** — listing media outlets without context. Pick one, say what was said.
3. **Superficial -ing phrases** — "highlighting...", "ensuring...", "reflecting...", "showcasing...", "fostering...". NL: tacked-on clauses like "waarmee ... wordt benadrukt", "wat zorgt voor ...", "waarbij ... centraal staat", "en draagt zo bij aan ...". Delete or expand with real sources.
4. **Promotional language** — "nestled", "vibrant", "breathtaking", "groundbreaking", "renowned", "stunning", "must-visit". NL: "gelegen in het hart van", "bruisend", "adembenemend", "baanbrekend", "gerenommeerd", "prachtig", "een absolute aanrader". Use neutral descriptions.
5. **Vague attributions** — "Experts believe", "Industry reports suggest", "Some critics argue". NL: "Experts zijn van mening", "Volgens rapporten uit de sector", "Critici stellen". Name the source or delete.
6. **Formulaic challenges** — "Despite challenges... continues to thrive." NL: "Ondanks uitdagingen blijft ... groeien." Replace with specific facts.

### Language

7. **AI vocabulary** — Additionally, crucial, delve, enduring, enhance, fostering, garner, interplay, intricate, landscape (abstract), pivotal, showcase, tapestry (abstract), testament, underscore, vibrant. NL: Daarnaast/Bovendien (as sentence opener), cruciaal, essentieel, duiken in, verdiepen in, naadloos, robuust, optimaliseren, bevorderen, wisselwerking, complex/veelzijdig, landschap (abstract), sleutelrol, onderstrepen, benadrukken, een rijk palet aan, van onschatbare waarde, holistisch. Replace with plain words.
8. **Copula avoidance** — "serves as", "stands as", "boasts", "features". NL: "fungeert als", "dient als", "geldt als", "beschikt over", "biedt". Just say "is" or "has" (NL: "is", "heeft").
9. **Negative parallelisms** — "It's not just X, it's Y." NL: "Het is niet alleen X, het is Y." / "Niet zomaar X, maar Y." State the point directly.
10. **Rule of three** — forcing ideas into groups of three. Use the natural number.
11. **Synonym cycling** — protagonist/main character/central figure/hero in one paragraph. Pick one, repeat it.
12. **False ranges** — "from X to Y" where X and Y aren't on a meaningful scale. NL: "van X tot Y". List topics directly.

### Style

13. **Em dash overuse** — avoid em dashes entirely. Use periods, commas, or parentheses. Em dashes are an AI tell.
14. **Colon overuse** — colons are fine before a list or example. Not as mid-sentence connectors. "If you're coming from traditional automation: instead of registering event handlers, you describe conditions" adds nothing with the colon. Rewrite to let the point stand on its own without comparison framing. "Describing when the scheduler should fire works best as plain English." Same meaning, no crutch punctuation.
15. **Boldface overuse** — don't bold every proper noun or acronym.
16. **Inline-header lists** — "**Performance:** Performance improved..." Convert to prose.
17. **Title case headings** — use sentence case.
18. **Decorative emojis** — remove from headings and bullets.
19. **Curly quotes** — replace with straight quotes.

### Communication artifacts

20. **Chatbot phrases** — "I hope this helps!", "Let me know if...", "Of course!", "Certainly!" NL: "Ik hoop dat dit helpt!", "Laat het me weten als...", "Natuurlijk!", "Zeker!", "Goed punt!" Remove.
21. **Cutoff disclaimers** — "While specific details are limited..." NL: "Hoewel specifieke details beperkt zijn..." Find sources or remove.
22. **Sycophantic tone** — "Great question! You're absolutely right!" NL: "Goede vraag! Je hebt helemaal gelijk!" Respond directly.

### Filler

23. **Filler phrases** — "In order to" → "To". "Due to the fact that" → "Because". "It is important to note that" → delete. NL: "Teneinde" / "Om ervoor te zorgen dat" → "Om". "Vanwege het feit dat" / "Dit komt doordat" → "Omdat". "Het is belangrijk om op te merken dat" / "Het is goed om te weten dat" → delete. "Op het gebied van" / "Met betrekking tot" → "Over", "bij".
24. **Excessive hedging** — "could potentially possibly be argued that it might" → "may". NL: "zou mogelijk eventueel kunnen" → "kan".
25. **Generic conclusions** — "The future looks bright." NL: "De toekomst ziet er rooskleurig uit.", "Kortom, ...", "Al met al, ...". State specific plans or facts.
