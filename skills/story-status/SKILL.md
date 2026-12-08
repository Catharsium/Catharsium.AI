---
name: story-status
description: Find the user's own open Azure DevOps pull requests for a Jira story, work out per PR what is left (review comments to handle, or reviewers to nudge), then walk through the PRs one by one, handling clear-cut comments directly and asking the user only for real decisions. Use only when the user explicitly invokes it (e.g. "/story-status", "/story-status ABC-12345").
disable-model-invocation: true
author: Thierry Brachthuizer
---

# Story status

Je zoekt uit welke pull requests de gebruiker voor een story heeft gemaakt die
nog open staan, en wat er per PR nog moet gebeuren. Daarna loop je de PR's één
voor één met de gebruiker door en handel je af wat je zelf kunt.

Zoek alles zelf uit wat je kunt vinden. Vraag de gebruiker alleen om een keuze
die echt bij de gebruiker ligt (zie [Vragen](#vragen-aan-de-gebruiker)).

De teamregels en het beleid uit CLAUDE.md blijven gelden; waar ze strenger zijn,
gaan zij voor. Laad de teamskills (dev-code, dev-tests, dev-packages, dev-pr)
zodra je code wijzigt of op een PR reageert, zoals CLAUDE.md voorschrijft.

## Lokale instellingen

Wat per omgeving verschilt (Azure DevOps-organisatie, de naam van de gebruiker
in Azure DevOps, de repo's om te doorzoeken, MCP-tools en hun beperkingen, de
repomap, Jira-URL) staat in `~/.claude/story-status.local.md`; een voorbeeld
staat naast deze skill. Lees het vóór stap 1. Ontbreekt een instelling die je
nodig hebt, vraag die dan. Raad geen URL's.

## Wat je mag

Een expliciete opdracht voor deze skill geeft toestemming voor:

- PR's, commentaarthreads en Jira-issues lezen.
- Een reviewcommentaar dat je zelf kunt afhandelen (zie stap 4) direct
  afhandelen: de fix op de bronbranch van die PR committen en pushen, en in de
  thread reageren.
- Na een keuze van de gebruiker die keuze uitvoeren op dezelfde manier.

## Wat je nooit doet

- Nooit mergen, goedkeuren, abandonen of auto-complete aanzetten.
- Niet pushen naar `main`/`master` of naar een andere branch dan de bronbranch
  van de PR. Geen rebase of force-push (dev-pr: merge main, niet rebasen).
- Geen threads afhandelen op PR's van anderen, en geen seintjes zelf versturen:
  de gebruiker stuurt ze.
- Nooit om een token of wachtwoord vragen.

## Stappen

### 1. De story bepalen

- Heeft de gebruiker een Jira-key meegegeven, gebruik die.
- Anders: kijk in het gesprek naar de story waar jullie mee bezig zijn, en naar
  de branchnaam van de repo in de werkmap. Is de key daarmee eenduidig, gebruik
  hem en noem hem in je eerste bericht.
- Is hij niet eenduidig, vraag hem.

Haal de story op. Is de key een subtaak, ga dan naar de parent. Verzamel de keys
van de story en al haar subtaken: een PR kan naar een subtaak verwijzen.

### 2. De PR's vinden

De MCP-tools zoeken per repo, niet over alle repo's. Verzamel kandidaten uit:

- PR-links in de beschrijving en comments van de story en haar subtaken (een
  code-reviewsubtaak bevat meestal de PR-link) en in hun issuelinks;
- de repo's uit de lokale instellingen en de repo's uit die PR-links: haal per
  repo de actieve PR's op en houd de PR's waarvan de bronbranch of titel een van
  de verzamelde keys bevat (hoofdletterongevoelig; een branch kan ook
  `feature/<key>-...` heten).

Houd alleen de PR's die **actief** zijn en die **de gebruiker** heeft gemaakt
(`createdBy` gelijk aan de naam uit de lokale instellingen). Staat een repo niet
op de allowlist of geeft een tool een fout, noem dat in het overzicht en ga door.

### 3. Per PR de stand bepalen

Haal per PR de details (reviewers en stemmen, checks, mergestatus) en de
commentaarthreads op. Doe dit voor alle PR's tegelijk.

Deel elke thread in:

| Thread | Betekenis |
|--------|-----------|
| Status `active` of `pending`, laatste comment van een ander | **Jij**: de gebruiker moet hem oppakken. |
| Status `active` of `pending`, laatste comment van de gebruiker (ook "via Claude") | **Wacht op reviewer**: beantwoord, de reviewer moet reageren of sluiten. |
| Status `fixed`, `closed`, `wontFix` of `byDesign` | **Afgehandeld**. |

Een thread zonder comments van anderen (een eigen notitie) telt niet mee.

Bepaal dan per reviewer of die een **seintje** moet krijgen: de reviewer heeft threads
op deze PR, geen daarvan staat nog op **Jij**, minstens één staat op **Wacht op
reviewer** of is na de laatste comment van de reviewer door de gebruiker afgehandeld,
en de PR is door deze reviewer nog niet goedgekeurd (stem leeg, "waiting for author" of
"rejected"). Is er al goedgekeurd, dan is een seintje niet nodig.

Geef één overzicht, één regel per PR: repo, nummer, titel, aantal threads op
**Jij**, wie een seintje moet krijgen, en wat er verder ontbreekt (falende
check, conflict, geen reviewers, goedkeuring). Noem ook PR's die je vond maar
oversloeg (niet van de gebruiker, niet actief, fout) in één regel. Zijn er geen
PR's met iets te doen, zeg dat en stop.

### 4. De PR's één voor één doorlopen

Begin met de PR met de meeste threads op **Jij**. Per PR:

**a. Kop.** De PR-URL, de titel en de stand uit stap 3.

**b. Threads op Jij beoordelen.** Start per thread een subagent
(`general-purpose`), allemaal tegelijk. Ze lezen alleen; ze wijzigen niets en
reageren niet. Geef elke subagent:

- de PR (project, repo, id, URL), de threadId, het bestand en de regel;
- de volledige thread;
- waar de code staat: de repo in de repomap uit de lokale instellingen, op de
  bronbranch van de PR (clone of fetch eerst, zie hieronder);
- de opdracht: lees de code rond de regel, de diff van de PR en wat verder
  nodig is, laad de teamskills die bij het onderwerp horen, en geef terug:
  - **soort**: `code`, `antwoord` of `code en antwoord`;
  - **oordeel**: `direct` of `keuze`. `Direct` mag alleen als het voorstel
    overduidelijk klopt en binnen de PR valt, of als het alleen een vraag om
    uitleg is waarvan het antwoord in de code of de story staat. In alle andere
    gevallen `keuze`: smaak, ontwerp, scope, onenigheid met de reviewer, twijfel
    over de feiten, of een gevolg buiten de PR;
  - bij `direct`: de concrete wijziging (bestanden, wat) en/of de concept-reactie;
  - bij `keuze`: de context die de gebruiker nodig heeft (relevante code met
    pad en regel, waarom het zo is gebouwd, wat de story zegt), twee of drie
    opties met gevolgen, en een aanbeveling met reden.

Zorg vóór je de subagents start dat de repo lokaal op de bronbranch staat en
bij is met de remote (`git fetch`, `git switch <bronbranch>`, `git pull
--ff-only`). Staan er lokale wijzigingen of zit hij op een andere branch met
werk, gebruik dan een aparte worktree.

**c. Direct afhandelen.** Voer de `direct`-threads zelf uit, na elkaar, niet in
de subagents (die zouden elkaars wijzigingen raken):

- Controleer het oordeel van de subagent kort; twijfel je, maak er een `keuze`
  van.
- Code: wijzig volgens de teamregels, bouw en test, en volg de "Checklist voor
  het pushen" uit dev-pr. Bundel de wijzigingen van één PR in zo min mogelijk
  commits en push één keer.
- Reageer daarna in elke thread: wat je deed met de commit-hash, of het
  antwoord op de vraag. Kort en in de taal van de reviewer.
- Pushen of reageren geweigerd (bijvoorbeeld geen eigen PAT): meld wat de
  gebruiker moet doen volgens de lokale instellingen en ga door met de rest.

**d. Keuzes voorleggen.** Per `keuze`-thread, één vraag tegelijk. Toon eerst in
een gewoon bericht:

- de comment letterlijk, met auteur, bestand en regel, en de link naar de PR;
- daaronder de context van de subagent;
- de opties en je aanbeveling.

Stel daarna de vraag met `AskUserQuestion` (aanbeveling eerst, korte context in
de vraag zelf). Voer de gekozen optie uit zoals in c. Kiest de gebruiker
"zelf doen" of "overslaan", laat de thread dan staan.

**e. Afsluiten van de PR.** Geef:

- welke threads je afhandelde (met commit of reactie) en welke nog open staan;
- dat de gebruiker de beantwoorde threads zelf op "Resolved" kan zetten als de
  tools dat niet kunnen (zie de lokale instellingen);
- per reviewer die nu een seintje moet krijgen, de tekst in een eigen
  codeblok, zodat de tekst makkelijk te kopiëren is:

  ```
  Ik heb je comments bekeken, wil je opnieuw naar <PR-URL> kijken?
  ```

Ga dan door naar de volgende PR, zonder te vragen of dat mag.

### 5. Overdracht

Sluit af met één overzicht: per PR de URL, wat er is gedaan, wat er nog open
staat en bij wie, en de seintjes die nog verstuurd moeten worden.

## Vragen aan de gebruiker

Een vraag in een gewoon bericht wordt niet gezien. Gebruik `AskUserQuestion`,
één vraag tegelijk, met alle context in de vraag en je aanbeveling als eerste
optie.

Vraag alleen als:

- de Jira-key niet eenduidig te bepalen is, of een lokale instelling ontbreekt;
- een reviewcommentaar een `keuze` is;
- een fix niet te bouwen of te testen is, of tests rood worden;
- de volgende stap buiten [Wat je mag](#wat-je-mag) valt.

Beslis al het andere zelf en noem het in de overdracht.
