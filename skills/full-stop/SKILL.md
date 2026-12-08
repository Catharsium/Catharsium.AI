---
name: full-stop
description: Take a task end-to-end to an Azure DevOps pull request that is ready to merge, without ever merging it. Use only when the user explicitly asks for "full stop" as an instruction (e.g. "full stop", "doe dit full stop", "/full-stop"); not when "full stop" is just emphasis in a sentence.
---

# Full stop

Auteur: Thierry Brachthuizer

Je voert de taak zelfstandig uit, van de huidige stand tot een pull request in
Azure DevOps die klaar is om te mergen. Daar stop je. Het mergen doet de
gebruiker zelf.

De gebruiker kijkt niet mee terwijl je werkt. Tussentijdse berichten worden pas
veel later gelezen. Werk dus door tot de overdracht en stop niet halverwege
met een vraag in een gewoon bericht.

Deze skill is op zichzelf compleet: roep geen andere skills aan om deze
workflow uit te voeren. De teamregels en het beleid uit CLAUDE.md blijven
gelden. Deze skill vervangt ze niet, en waar ze strenger zijn, gaan zij voor.

## Lokale instellingen

Wat per organisatie of omgeving verschilt, staat niet in deze skill maar in
`~/.claude/full-stop.local.md`. Lees dat bestand vóór stap 1. Een voorbeeld
staat naast deze skill in `full-stop.local.example.md`.

De instellingen bepalen onder meer:

- waar de repo's staan;
- de Jira-URL voor links naar issues;
- de Azure DevOps- en Jira-koppelingen (MCP-tools) en eventuele beperkingen;
- wat de gebruiker moet doen als pushen geweigerd wordt;
- welke poorten en browser je voor bewijs mag gebruiken.

Ontbreekt het bestand of een instelling die je nodig hebt, vraag die dan in
stap 1 (zie [Vragen](#vragen-aan-de-gebruiker)). Raad geen URL's.

## Wat je mag

Een expliciete "full stop"-opdracht geeft toestemming voor:

- Een branch maken voor deze taak, en daarop committen en pushen.
- Een pull request maken en de titel en beschrijving bijwerken.
- In Jira een code-reviewtaak maken als subtaak van de story (zie stap 9).
- In Jira een comment op de story plaatsen met de gemaakte keuzes (zie stap 10).
- Reageren op reviewcommentaar in de PR en fixes pushen.
- `origin/main` (of `origin/master`) in de taakbranch mergen als die achterloopt.
- De testmethoden gebruiken die je nodig hebt voor het bewijs, zonder eerst te
  vragen: bouwen, unit tests, de app starten op een poort uit de lokale
  instellingen, een headless browser voor een screenshot. Regels over *hoe* je
  test blijven gelden.

## Wat je nooit doet

- **Nooit mergen.** Ook niet via auto-complete, een pipeline, een andere tool
  of door een subagent.
- Auto-complete niet aanzetten. Staat het aan op de PR, vraag de gebruiker dan
  om het uit te zetten voordat je verder pusht. Anders kan de PR mergen zonder
  de gebruiker.
- De PR niet goedkeuren, niet abandonen en geen policies omzeilen.
- Nooit pushen naar `main`/`master` of naar een andere branch dan die van deze
  taak.
- Geen rebase en geen force-push meer zodra de PR open staat. Bijwerken gaat
  met een merge van `origin/main`. Force-push alleen als de gebruiker erom vraagt,
  en dan met `--force-with-lease`.
- Geen data verwijderen, niets aan productie of omgevingen buiten de repo
  wijzigen.
- Nooit om een token of wachtwoord vragen.

## Stappen

### 1. Voorbereiden

- Lees de lokale instellingen.
- Bepaal de repo (op de plek uit de lokale instellingen), het Azure
  DevOps-project en de reponaam uit `git remote get-url origin`.
- Bepaal de Jira-key van de taak die je uitvoert (bijvoorbeeld `ABC-12345`).
  Weet je die niet, vraag het (zie [Vragen](#vragen-aan-de-gebruiker)).
- Haal de taak op in Jira en bepaal de story:
  - Is de taak een subtaak, dan is de parent de story.
  - Is de taak zelf een story, dan is de taak de story.
  - Is de story niet eenduidig te bepalen, of kun je de taak of de story niet
    ophalen (let op beperkingen uit de lokale instellingen), vraag het dan nu.
    Wacht daar niet mee tot het eind.
- Houd vanaf nu een keuzelog bij voor stap 10. Noteer bij elke keuze direct
  wie hem nam (de gebruiker via `AskUserQuestion` of jij zelf), wat er gekozen
  is, waarom, en welk alternatief afviel.
- Kijk in Azure DevOps (pull requests filteren op `sourceBranch`) of er al een
  PR voor deze taak is. Zo ja, werk daarop verder en ga naar stap 2.
- Anders: `git fetch origin`, en dan
  `git switch -c <Jira-key>-<korte-omschrijving> --no-track origin/main`
  (of `origin/master`). Controleer met `git branch -vv` dat de branch geen
  remote volgt.

### 2. De wijziging maken

Maak de kleinste wijziging die het doel bereikt. Los het geval op dat speelt,
niet elk geval dat zou kunnen spelen. Verbeteringen naast het doel komen in een
eigen commit en worden in de PR-beschrijving genoemd.

### 3. Bewijzen

Bewijs is wat je zelf in deze sessie hebt gezien: uitvoer van een commando, een
reproductie, een screenshot. Gebruik het meest directe bewijs:

- Reproduceer het probleem, pas de fix toe en zie dezelfde reproductie slagen.
- Bouw en test de geraakte projecten (de projecten, niet de solution).
- Een tijdelijke test die voor de fix faalt en erna slaagt, is geldig bewijs.
  Hoort die test niet blijvend in de repo, verwijder hem dan voor het committen
  en noem hem in de verificatie.
- Voor UI- en runtimegedrag: start de app en kijk. Groene tests met mocks
  bewijzen niet dat het in de app werkt.

Kun je een wijziging niet bewijzen, dan heb je geen volledig vertrouwen. Vraag
het de gebruiker.

### 4. Onafhankelijke review

Laat de diff reviewen door een subagent (Agent-tool, `general-purpose`). Geef
hem de diff, het doel en wat buiten scope valt. Geef hem niet je eigen oordeel.
Vraag om bevindingen met een ernst:

- `blocker`: het bedoelde geval werkt niet.
- `should`: een echte bug die gebruikers zullen raken, binnen het doel.
- `nit`: de rest.

Controleer elke bevinding zelf. Los blockers en shoulds op met de kleinste fix
en bewijs die. Wijs nits af met een reden in één regel en noem ze als
vervolgpunt. Maximaal drie rondes; latere rondes kijken alleen naar gewijzigde
code en open punten. Stop eerder als er alleen nits over zijn. Een punt waar je
het na twee rondes niet over eens wordt, leg je aan de gebruiker voor.

### 5. Opruimen en controleren

Doorloop de teamregels voor opruimen en de checklist voor het pushen. Lees je
eigen diff regel voor regel. Verwijder steigerwerk.

### 6. Pushen en de PR maken

- Controleer met `git branch --show-current` dat je op de taakbranch staat.
- Push de branch. Wordt dat geweigerd (bijvoorbeeld 403), vraag de gebruiker
  dan om de actie uit de lokale instellingen. Vraag nooit om het token zelf.
- Maak de PR in Azure DevOps naar `main`/`master`.
  - De titel wordt de squash-commit: eerst waarom, dan wat.
  - De beschrijving begint met het probleem of de aanleiding, daarna de
    oplossing in een paar zinnen.
  - Sluit af met een sectie **Verificatie**: wat je draaide en wat je zag, en
    wat je niet kon verifiëren. Geen blijvende test toegevoegd? Schrijf dan
    `Tests behouden: geen` en noem het bewijs.

### 7. De PR bewaken

Haal de stand van de PR op (builds, policies, reviewers, mergestatus,
auto-complete) en de commentaren.

- **Build of policy faalt:** zoek uit of het aan de wijziging ligt of aan de
  infrastructuur. Los echte fouten op, bewijs de fix en push.
- **Reviewcommentaar:** handel alleen commentaar af dat nieuwer is dan je
  laatste push. Controleer elk punt tegen de code. Los echte punten op en
  bewijs de fix. Wijs de rest af met een reden. Begin elke reactie met
  `Claude: `. Kun je threads niet sluiten, noem open threads dan in de
  overdracht.
- **Branch loopt achter of heeft conflicten:** merge `origin/main` in de
  branch, los conflicten op, bouw en test opnieuw, push.
- **Een andere PR maakt deze overbodig:** stop en vraag de gebruiker. Sluit de
  PR niet zelf.

Wachten op builds of reviewers: start in de achtergrond `sleep 300` (Bash met
`run_in_background`). Je wordt gewekt als die klaar is; kijk dan opnieuw. Geen
eigen pollscripts en geen berichten als "nog aan het wachten". Wacht in
totaal hooguit twee uur op mensen. Daarna draag je over met de status
"Wacht op review".

Zorg na elke push dat het bewijs en de review de nieuwe diff dekken.

### 8. De poort

De PR is klaar om te mergen als op de laatste commit:

- het bewijs elke wijziging in de diff dekt;
- de verplichte builds en policies groen zijn;
- elk reviewpunt is opgelost of met een reden afgewezen;
- geen reviewer nog "Waiting for author" of "Rejected" heeft staan;
- de branch bij is met `main` en Azure DevOps geen conflicten meldt;
- auto-complete niet aan staat.

Haal vlak voor de overdracht de PR nog één keer op. Is hij inmiddels door
iemand anders gemerged, meld dat dan.

### 9. Code-reviewtaak in Jira maken

Deze stap is verplicht zodra de PR de status **Klaar om te mergen** of **Wacht
op goedkeuring** heeft. Is de status **Geblokkeerd**, maak de taak dan niet en
meld dat in de overdracht.

- Kijk eerst of er al een code-reviewtaak voor deze PR onder de story staat
  (de story ophalen, of zoeken met de PR-link als tekst). Bestaat die al, maak
  dan geen tweede en gebruik de bestaande.
- Maak anders een subtaak:
  - `project`: het project van de story (het deel vóór het streepje in de key);
  - `parent`: de key van de story;
  - `summary`: `Code review: <titel van de PR>`;
  - `description`: de link naar de PR, de branch, de key van de uitgevoerde
    taak, in twee of drie zinnen wat er veranderde, waar de reviewer op moet
    letten, en de status van de PR.
- Lukt het maken niet, meld dan de foutmelding in de overdracht en wat er nodig
  is. Zeg niet dat de taak gemaakt is.

De link naar een issue is `<Jira-URL>/browse/<key>`, met de Jira-URL uit de
lokale instellingen.

### 10. Keuzes vastleggen in Jira

Deze stap is altijd verplicht, ook als de status **Geblokkeerd** is.

Plaats één comment op de **story**:

- begin met `Claude: `;
- verwijs naar de uitgevoerde taak (key en link) en naar de PR;
- daarna twee lijsten uit je keuzelog:
  - **Keuzes van de gebruiker**;
  - **Keuzes van Claude**, inclusief afgewezen reviewpunten.
- Per keuze één regel: wat er gekozen is, waarom, en welk alternatief afviel.
  Is een lijst leeg, schrijf dan `Geen`.
- Geen code, geen secrets en geen persoonsgegevens.

Lukt het plaatsen niet, meld dan de foutmelding in de overdracht en zeg niet
dat de comment geplaatst is.

### 11. Overdracht

Sluit af met één bericht met:

- de link naar de code-reviewtaak in Jira, bovenaan; of, als die niet gemaakt
  is, waarom niet;
- de link naar de story met de keuzes-comment; of, als die niet geplaatst is,
  waarom niet;
- de link naar de PR en de laatste commit;
- de status, één van:
  - **Klaar om te mergen:** de poort is gehaald.
  - **Wacht op goedkeuring:** alleen een menselijke goedkeuring ontbreekt.
    Controleer dat dit echt het enige is.
  - **Geblokkeerd:** wat blokkeert, wat je hebt geprobeerd en wat er nodig is.
- het bewijs;
- de uitkomst van de review en de afgewezen punten met reden;
- de beslissingen die je zelf nam;
- de resterende risico's en vervolgpunten;
- expliciet: "De PR staat open en is niet gemerged."

## Vragen aan de gebruiker

Een vraag in een gewoon bericht wordt niet gezien. Gebruik `AskUserQuestion`,
en zet alle context in de vraag zelf: de PR-link, wat je blokkeert en de opties,
met je aanbeveling als eerste.

Vraag alleen als je zelf niet verder kunt:

- je kunt de wijziging niet bewijzen;
- de poort kan niet gehaald worden en je kunt dat niet zelf oplossen;
- de volgende stap valt buiten [Wat je mag](#wat-je-mag);
- het doel is onduidelijk op een manier die het resultaat verandert;
- de Jira-key ontbreekt, of de story is niet te bepalen of op te halen;
- een lokale instelling ontbreekt die je nodig hebt;
- auto-complete staat aan;
- een andere PR maakt deze overbodig.

Beslis al het andere zelf met verstandige standaarden, zet die beslissingen in
je keuzelog en noem ze in de overdracht. Komt er geen antwoord, kies dan de veilige weg: laat de PR
open en ongemerged, en begin je laatste bericht met de vraag.
