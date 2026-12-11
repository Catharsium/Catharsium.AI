---
name: todo
description: Give the user one overview of their open work across Azure DevOps and Jira - their own PRs (what each one waits for, whether a code-review task exists), the code reviews they still have to do, and their Jira tasks with inconsistencies between task status and PR - and write it to a fixed file. Use only when the user explicitly invokes it (e.g. "/todo").
disable-model-invocation: true
author: Thierry Brachthuizer
---

# Todo

Je maakt één overzicht van wat er bij de gebruiker openstaat: de eigen pull
requests, de code reviews die de gebruiker moet doen, en de eigen Jira-taken.
Per regel staat wat de volgende stap is. Daarna kan de gebruiker je een stap
laten uitvoeren.

De teamregels en het beleid uit CLAUDE.md blijven gelden; waar ze strenger zijn,
gaan zij voor.

## Lokale instellingen

Wat per omgeving verschilt (Azure DevOps-organisatie, de naam van de gebruiker
in Azure DevOps en Jira, de repo's om na te lopen, de MCP-tools en hun
beperkingen, de Jira-statussen, de map voor reviews en het pad van het
overzicht) staat in `~/.claude/todo.local.md`; een voorbeeld staat naast deze
skill. Lees het vóór stap 1. Ontbreekt een instelling die je nodig hebt, vraag
die dan. Raad geen URL's.

## Wat je mag

Een expliciete opdracht voor deze skill geeft toestemming voor:

- PR's, commentaarthreads en Jira-issues lezen;
- het overzichtsbestand schrijven.

Alles daarna gebeurt alleen op een opdracht van de gebruiker per item (zie
[stap 5](#5-vervolgstappen)).

## Wat je nooit doet

- Nooit mergen, goedkeuren, stemmen, abandonen of auto-complete aanzetten.
- Geen Jira-transitie, Jira-comment of PR-reactie zonder dat de gebruiker
  daar voor dat item om vroeg.
- Nooit om een token of wachtwoord vragen.

## Stappen

### 1. Jira ophalen

Zoek de issues op naam van de gebruiker, per open status uit de lokale
instellingen (één zoekopdracht per status, allemaal tegelijk). Haal ook de
issues op die de laatste 14 dagen op Done zijn gezet; die heb je nodig voor
stap 3.

Deel ze in:

- **Reviewtaken**: subtaken waarvan de titel begint met `Code review:`. Haal de
  PR-link uit de beschrijving en de werktaak uit de links.
- **Werktaken**: de rest. Een story met subtaken telt alleen als er geen
  subtaak op naam van de gebruiker staat.

### 2. Azure DevOps ophalen

Verzamel de repo's: die uit de lokale instellingen, plus de repo's uit de
PR-links van stap 1. Haal per repo de actieve PR's op, alle repo's tegelijk.
Geeft een repo een fout (bijvoorbeeld niet op de allowlist), noem dat onderaan
het overzicht en ga door.

Houd twee groepen:

- **Mijn PR's**: `createdBy` is de gebruiker.
- **Te reviewen**: een PR van een ander met de gebruiker als reviewer, of een
  PR uit een open reviewtaak.

Haal voor elke PR in beide groepen de details op (reviewers met stem, checks,
mergestatus). Haal voor Mijn PR's ook de commentaarthreads op. Doe dit allemaal
tegelijk.

### 3. Per item de stand bepalen

**Mijn PR's.** Deel elke thread in zoals in de skill `story-status`: een
thread is van de gebruiker (**Jij**) als hij `active` of `pending` is en het
laatste comment van een ander komt. Kies daarna één stand, de eerste die past:

| Stand | Wanneer |
|-------|---------|
| Conflict of check faalt | mergeconflict, of een build of policy faalt |
| Aanpassingen gevraagd | een reviewer stemde "waiting for author" of "rejected" |
| Comments te beoordelen | één of meer threads op **Jij** |
| Wacht op reviewer | iemand moet nog reageren of stemmen, en de gebruiker hoeft niets te doen |
| Klaar om te completen | goedgekeurd door het vereiste aantal, checks groen, geen open threads, geen conflict |

Zet erbij:

- **Reviewtaak**: is er in Jira een subtaak `Code review:` met de link naar
  deze PR? Staat die niet tussen de resultaten van stap 1, zoek dan op het
  PR-nummer of op de key uit de branchnaam. Geen reviewtaak is een
  aandachtspunt.
- de Jira-key uit de branchnaam of titel, en de status van die taak.

**Te reviewen.** Per PR: auteur, de stem van de gebruiker, de reviewtaak met
haar status, en of er al een review staat in de reviewmap (`<key> Review
*.md`, met `<key>` de key van de werktaak). Te doen is een PR waarop de
gebruiker nog niet stemde, of een reviewtaak die nog niet op Done staat.

**Werktaken.** Per taak: status en de gekoppelde PR's (via de key in branch of
titel). Markeer wat niet klopt:

- de PR is gemerged of gesloten, maar de taak staat nog op een open status vóór
  Ready for test;
- de taak staat op Ready for test of later, maar er staat nog een actieve PR;
- de taak staat op In Progress zonder PR en is al 14 dagen niet bijgewerkt;
- een reviewtaak staat open, maar de PR is al gemerged of gesloten.

### 4. Het overzicht

Schrijf het overzicht naar het pad uit de lokale instellingen (overschrijf het
vorige) en toon hetzelfde in de terminal. Vermeld bovenaan datum en tijd.
Gebruik deze indeling, met een kopje per blok en een tabel of een regel per
item. Sla een leeg blok niet over: schrijf `Niets`.

1. **Nu doen**: alles waar de gebruiker zelf aan zet is, op volgorde: aanpassingen
   gevraagd, conflicten en falende checks, comments te beoordelen, klaar om te
   completen, reviews te doen, inconsistenties in Jira.
2. **Mijn PR's**: repo, PR-nummer met link, titel, Jira-key, stand, reviewtaak
   (key of `ontbreekt`).
3. **Te reviewen**: repo, PR-nummer met link, titel, auteur, reviewtaak met
   status, review aanwezig ja/nee.
4. **Mijn Jira-taken**: key, titel, status, PR's, aandachtspunt.
5. **Wacht op anderen**: PR's en taken waar de gebruiker niets hoeft te doen,
   en wie aan zet is.
6. **Niet bekeken**: repo's met een fout en issues die je niet kon ophalen.

Houd het kort. Geen uitleg per regel als de stand genoeg zegt.

### 5. Vervolgstappen

Sluit af met de vraag waar de gebruiker mee verder wil. Mogelijke opdrachten en
hoe je ze uitvoert:

- **Comments van een PR afhandelen**: werk volgens de skill `story-status`,
  vanaf stap 3, voor die PR.
- **Een review doen**: laad de teamskills (dev-code, dev-tests, en
  dev-qualityassurance of dev-packages als de diff dat raakt), haal de PR lokaal
  op in de repomap en schrijf de review naar de reviewmap als `<key> Review
  <datum>.md`. Reageren of stemmen in de PR doet de gebruiker, tenzij die
  expliciet vraagt om comments te plaatsen.
- **Een reviewtaak doorzetten**: de reviewtaak naar de status uit de lokale
  instellingen (`Na een review`). Laat de werktaak van de collega met rust.
  Noem de transitie en het issue en wacht op een ja, tenzij de gebruiker het in
  de opdracht al vroeg.
- **Een werktaak doorzetten**: toon de mogelijke transities en vraag welke.
- **Een reviewtaak maken voor een eigen PR**: volg stap 9 van de skill
  `implement-jira-task`.
