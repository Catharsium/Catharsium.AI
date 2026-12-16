---
name: implement-jira-task
description: Take a Jira task end-to-end to an Azure DevOps pull request that is ready to merge, without ever merging it. Use only when the user explicitly invokes it (e.g. "/implement-jira-task", "implement jira task ABC-12345").
disable-model-invocation: true
author: Thierry Brachthuizer
---

# Implement Jira task

Je voert de taak zelfstandig uit, van de huidige stand tot een pull request in
Azure DevOps die klaar is om te mergen. Daar stop je. Het mergen doet de
gebruiker zelf.

De gebruiker kijkt niet mee terwijl je werkt. Werk door tot de overdracht en
stel vragen alleen zoals in [Vragen](#vragen-aan-de-gebruiker) staat.

De teamregels en het beleid uit CLAUDE.md blijven gelden; waar ze strenger zijn,
gaan zij voor. Laad de teamskills (dev-code, dev-tests, dev-packages, dev-pr,
dev-qualityassurance) zoals CLAUDE.md voorschrijft. Start geen andere
workflow-skills, zoals /ship, /steward of grilling.

## Lokale instellingen

Wat per omgeving verschilt (repomap, Jira-URL, MCP-tools en hun beperkingen,
wat te doen bij een geweigerde push, poorten, browser en een lokale
testomgeving) staat in
`~/.claude/implement-jira-task.local.md`; een voorbeeld staat naast deze skill.
Lees het vóór stap 1. Ontbreekt een instelling die je nodig hebt, vraag die dan.
Raad geen URL's. Een link naar een issue is `<Jira-URL>/browse/<key>`.

## Wat je mag

Een expliciete opdracht voor deze skill geeft toestemming voor:

- Een branch voor deze taak maken, en daarop committen en pushen.
- Een pull request maken en de titel en beschrijving bijwerken.
- `origin/main` (of `origin/master`) in de taakbranch mergen.
- Reageren op reviewcommentaar in de PR en fixes pushen.
- In Jira een code-reviewsubtaak maken en die aan de uitgevoerde taak koppelen
  (stap 9), en een comment op de story plaatsen (stap 10). Andere Jira-issues
  alleen na overleg (zie Vragen).
- Bouwen, testen, de app starten op een poort uit de lokale instellingen en een
  headless browser gebruiken voor bewijs.
- Subagents starten voor de controle in stap 4.
- De lokale testomgeving uit de lokale instellingen gebruiken: de taakbranch
  erin uitchecken, diensten herstarten en testdata opnieuw laden, binnen de
  regels die daar staan.

## Wat je nooit doet

- **Nooit mergen.** Ook niet via auto-complete, een pipeline, een andere tool
  of een subagent.
- Auto-complete niet aanzetten. Staat het aan, vraag de gebruiker het uit te
  zetten voordat je verder pusht.
- De PR niet goedkeuren, niet abandonen en geen policies omzeilen.
- Niet pushen naar `main`/`master` of een andere branch dan die van deze taak.
- Geen rebase of force-push zodra de PR open staat (dev-pr).
- Geen data verwijderen, niets buiten de repo wijzigen. De enige uitzondering
  is de lokale testomgeving, zoals hierboven.
- Nooit om een token of wachtwoord vragen.

## Stappen

### 1. Voorbereiden

- Bepaal de repo, het Azure DevOps-project en de reponaam
  (`git remote get-url origin`).
- Bepaal de Jira-key van de taak. Haal de taak op en bepaal de story: bij een
  subtaak de parent, anders de taak zelf. Lukt een van beide niet, vraag het nu.
- Is het security-reviewveld van de story leeg, leg dat dan nu voor (dev-code).
- Maak de claimlijst: alles wat waar moet zijn als deze taak af is. Neem elk
  acceptatiecriterium en elke eis uit de story en de taak op, met de
  letterlijke brontekst, plus het bestaande gedrag dat niet mag veranderen.
  Formuleer elke claim zo dat iemand hem kan weerleggen. Dekt de taak maar een
  deel van de story, zet de rest er dan bij als "buiten deze taak", met de
  reden. Spreken de story en de taak elkaar tegen, vraag het nu.
- Houd vanaf nu een keuzelog bij: per keuze wie hem nam (gebruiker of Claude),
  wat, waarom, en welk alternatief afviel.
- Zoek een open PR voor deze taak: actieve PR's ophalen en filteren op een
  bronbranch die met de Jira-key begint. Bestaat die, werk daarop verder.
- Anders: maak vanaf `origin/main` (of `origin/master`) de branch
  `<Jira-key>-<korte-omschrijving>` volgens dev-pr (`--no-track`).

### 2. De wijziging maken

Maak de kleinste wijziging die het doel bereikt. Los het geval op dat speelt,
niet elk geval dat zou kunnen spelen. Bepaal met dev-qualityassurance of er een
QA-test nodig is.

### 3. Bewijzen

Bewijs is wat je zelf in deze sessie hebt gezien: uitvoer van een commando, een
reproductie, een screenshot. Gebruik het meest directe bewijs:

- Reproduceer het probleem, pas de fix toe en zie dezelfde reproductie slagen.
- Nieuwe en gewijzigde logica krijgt blijvende unit tests (dev-pr). Een
  tijdelijke test of reproductie mag alleen weg als hij geen gespecificeerd
  gedrag dekt; noem hem dan in de verificatie.
- Voor UI- en runtimegedrag: start de app en kijk. Groene tests met mocks
  bewijzen niet dat het in de app werkt.
- Raakt de wijziging een keten van diensten en is er een lokale testomgeving,
  speel het geval dan ook daar na.

Steun per claim waar het kan op twee verschillende soorten bewijs, waarvan
minstens één het gedrag zelf laat zien: unit tests, QA-tests, API-aanroepen,
een UI-scenario met screenshot, databasecontrole, logs, of hetzelfde geval op
de oude en de nieuwe code. De lokale testomgeving is nooit het enige bewijs, en
een stub bewijst niets over de echte externe partij.

Kun je een wijziging niet bewijzen, vraag het de gebruiker.

### 4. Onafhankelijk controleren

Doe eerst de falsifiers, dan de review. De falsifiers toetsen of de wijziging
doet wat de story vraagt, de review zoekt fouten in de code.

#### Falsifiers

Laat subagents (`general-purpose`) proberen de claims te weerleggen. Verdeel de
claims over hooguit drie falsifiers die tegelijk draaien. Geef elke falsifier:

- de volledige tekst van de story en de taak, zijn claims met hun brontekst en
  wat buiten deze taak valt;
- het pad van de repo, de branch en de diff;
- de bewijsmethodes die er zijn, met de regels uit de lokale instellingen;
- niet je eigen bewijs, oordeel of twijfels.

Geef deze opdracht mee:

- Probeer elke claim te weerleggen door iets uit te voeren. Alleen code lezen
  is genoeg om een weerlegging te vinden, niet om gedrag te bevestigen.
- Kies zelf de methodes en combineer ze. Probeer ook grenswaarden, foutpaden,
  ontbrekende rechten, bestaande data en de oude code als vergelijking.
- Controleer of de tests falen als je de wijziging terugdraait of breekt.
- Vergelijk de story met de diff: welke eis mist, en wat doet de diff dat
  niemand vroeg? Mist de claimlijst een eis, meld die.
- Wijzig niets in de taakbranch; werk in een eigen kopie in de scratchmap.
- Geef per claim een oordeel: `weerlegd`, `niet weerlegd` of
  `niet te toetsen`, met wat je uitvoerde, wat je zag en wat je niet toetste.

De lokale testomgeving is gedeeld: laat hooguit één agent tegelijk erin werken
en zet zelf vooraf de juiste code klaar.

Verwerk de oordelen:

- `weerlegd`: reproduceer het zelf. Klopt het, los het op met de kleinste fix
  en bewijs die. Klopt het niet, leg vast waarom.
- `niet te toetsen`: zoek een andere methode. Is die er niet, dan is de claim
  niet bewezen; vraag het de gebruiker.
- `niet weerlegd` zonder uitgevoerde controle telt als `niet te toetsen`.
- Een gemiste eis wordt een nieuwe claim.

#### Na elke iteratie opnieuw

Een iteratie is elke latere wijziging van de code: een fix na een falsifier, de
review, Sonar, een build of reviewcommentaar, en ook een merge van
`origin/main` die de geraakte code verandert. Start na elke iteratie, vóór de
push, nieuwe falsifiers voor de claims die de wijziging kan raken en de claims
die nog open staan. Twijfel je of een claim geraakt wordt, neem hem mee. Noteer
waarom de overige claims niet geraakt zijn. Bundel fixes uit één ronde in één
iteratie. Verandert alleen tekst of opmaak, dan is een nieuwe ronde niet nodig;
noteer dat.

Is dezelfde claim na drie rondes nog weerlegd, vraag het de gebruiker.

#### Review

Laat de diff reviewen door een subagent (`general-purpose`). Geef hem de diff,
het doel en wat buiten scope valt, niet je eigen oordeel. Vraag bevindingen met
een ernst:

- `blocker`: het bedoelde geval werkt niet.
- `should`: een echte bug die gebruikers zullen raken, binnen het doel.
- `nit`: de rest.

Controleer elke bevinding zelf. Los blockers en shoulds op met de kleinste fix
en bewijs die. Wijs nits af met een reden in één regel. Maximaal drie rondes;
latere rondes kijken alleen naar gewijzigde code en open punten. Stop eerder als
er alleen nits over zijn. Ben je het na twee rondes over een punt oneens, vraag
het de gebruiker.

### 5. Opruimen en controleren

Volg in dev-pr "Opruimen voor review" en de "Checklist voor het pushen"
volledig, inclusief Sonar met SARIF-log en NuGet audit. Verandert dit de code,
dan is dat een iteratie (stap 4).

### 6. Pushen en de PR maken

- Controleer met `git branch --show-current` dat je op de taakbranch staat.
- Push. Geweigerd (bijvoorbeeld 403)? Vraag de gebruiker om de actie uit de
  lokale instellingen.
- Maak de PR naar `main`/`master`, met titel en beschrijving volgens dev-pr.
  Sluit de beschrijving af met **Verificatie**: per claim kort het bewijs en
  het oordeel van de falsifiers, en wat je niet kon verifiëren.

### 7. De PR bewaken

Haal de stand op (builds, policies, reviewers, mergestatus, auto-complete) en
de commentaren.

- **Build of policy faalt:** ligt het aan de wijziging of aan de
  infrastructuur? Los echte fouten op, bewijs de fix en push.
- **Reviewcommentaar:** handel commentaar af dat nieuwer is dan je laatste
  push. Los echte punten op en bewijs de fix; wijs de rest af met een reden.
  Threads die je niet kunt sluiten, noem je in de overdracht.
- **Branch loopt achter of conflicteert:** merge `origin/main`, los op, bouw en
  test opnieuw, push.
- **Een andere PR maakt deze overbodig:** vraag de gebruiker. Sluit niet zelf.

Wachten op builds of reviewers: start `sleep 300` in de achtergrond (Bash met
`run_in_background`) en kijk opnieuw als je gewekt wordt. Geen eigen
pollscripts, geen "nog aan het wachten"-berichten. Wacht in totaal hooguit twee
uur op mensen; draag daarna over met de status **Wacht op goedkeuring**.

Elke fix en elke merge hier is een iteratie: draai vóór de push de falsifiers
uit stap 4. Zorg na elke push dat het bewijs, de falsifiers en de review de
nieuwe diff dekken, en werk **Verificatie** in de PR bij.

### 8. De poort en de status

De PR is **Klaar om te mergen** als op de laatste commit:

- het bewijs elke wijziging in de diff dekt;
- elke claim bewezen is en door de falsifiers niet is weerlegd, of de gebruiker
  een open claim uitdrukkelijk heeft geaccepteerd;
- de verplichte builds en policies groen zijn;
- elk reviewpunt is opgelost of met een reden afgewezen;
- geen reviewer "Waiting for author" of "Rejected" heeft;
- de branch bij is met `main` en er geen conflicten zijn;
- auto-complete niet aan staat.

Ontbreekt alleen een menselijke goedkeuring (of review), dan is de status
**Wacht op goedkeuring**. Controleer dat dit echt het enige is. In alle andere
gevallen is de status **Geblokkeerd**.

Haal vlak voor de overdracht de PR nog één keer op. Is hij inmiddels gemerged,
meld dat.

### 9. Code-reviewtaak in Jira

Verplicht bij **Klaar om te mergen** en **Wacht op goedkeuring**. Bij
**Geblokkeerd** maak je hem niet en meld je dat.

- Staat er al een code-reviewtaak voor deze PR onder de story, gebruik die.
- Maak anders een subtaak: `project` van de story, `parent` de story,
  `summary` `Code review: <PR-titel>`, `description` met de PR-link, de branch,
  de key van de uitgevoerde taak, in twee of drie zinnen wat er veranderde,
  waar de reviewer op moet letten en de status.
- Koppel daarna elke code-reviewtaak (nieuw of bestaand) aan de uitgevoerde
  taak, met het linktype uit de lokale instellingen. Een Jira-link staat op
  beide issues, dus één link per code-reviewtaak is genoeg: de werktaak linkt
  dan naar de reviewtaak en de reviewtaak naar de werktaak. Haal eerst de
  uitgevoerde taak op en sla een koppeling over die er al staat. Is de
  uitgevoerde taak de story zelf, koppel dan toch; een subtaak is geen link.

### 10. Keuzes vastleggen in Jira

Altijd verplicht, ook bij **Geblokkeerd**. Plaats één comment op de story:

- verwijzing naar de uitgevoerde taak (key en link) en de PR;
- **Keuzes van de gebruiker** en **Keuzes van Claude** (inclusief afgewezen
  reviewpunten) uit je keuzelog, één regel per keuze: wat, waarom, welk
  alternatief afviel. Een lege lijst wordt `Geen`;
- geen code, secrets of persoonsgegevens.

Mislukt stap 9 of 10, meld dan de foutmelding in de overdracht en zeg niet dat
het gelukt is.

### 11. Overdracht

Sluit af met één bericht met:

- bovenaan de link naar de code-reviewtaak en of de koppeling met de
  uitgevoerde taak gelukt is, of waarom die er niet is;
- de link naar de story met de keuzes-comment, of waarom die er niet is;
- de link naar de PR en de laatste commit;
- de status, en bij **Geblokkeerd**: wat blokkeert, wat je probeerde en wat
  er nodig is;
- het bewijs: per claim de gebruikte methodes, het oordeel van de falsifiers en
  het aantal rondes, en wat alleen tegen stubs is getoetst;
- de resterende risico's en vervolgpunten, waaronder afgewezen nits;
- expliciet: "De PR staat open en is niet gemerged."

## Vragen aan de gebruiker

Een vraag in een gewoon bericht wordt niet gezien. Gebruik `AskUserQuestion`
en zet alle context in de vraag: de PR-link, wat je blokkeert en de opties, met
je aanbeveling als eerste.

Vraag alleen als:

- de Jira-key ontbreekt, de story niet te bepalen of op te halen is, of een
  lokale instelling ontbreekt;
- het security-reviewveld van de story leeg is;
- het doel onduidelijk is op een manier die het resultaat verandert;
- je de wijziging of een claim niet kunt bewijzen;
- de story en de taak elkaar tegenspreken, of een claim na drie rondes nog
  weerlegd is;
- je het na twee reviewrondes over een punt oneens blijft;
- je een nieuwe afhankelijkheid toevoegt (moet die op de wiki?) of een bug,
  beveiligingsrisico of afwijking van de acceptatiecriteria buiten scope laat
  (subtaak voor de PO?), zoals dev-pr voorschrijft;
- de poort niet gehaald kan worden en je dat niet zelf oplost;
- auto-complete aan staat, of een andere PR deze overbodig maakt;
- de volgende stap buiten [Wat je mag](#wat-je-mag) valt.

Beslis al het andere zelf, zet het in je keuzelog en noem het in de overdracht.
Komt er geen antwoord, kies dan de veilige weg: laat de PR open en ongemerged,
en begin je laatste bericht met de vraag.
