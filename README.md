# Catharsium.AI

Mijn eigen hulpmiddelen voor werken met AI, vooral met Claude Code.

## skills

Skills voor Claude, per categorie in een submap. De repo is ook een plugin, zodat de skills alleen hier hoeven te staan:

- **Claude-app:** voeg `Catharsium/Catharsium.AI` toe als marketplace en installeer de plugin `catharsium`.
- **Claude Code:** `/plugin marketplace add Catharsium/Catharsium.AI` en daarna `/plugin install catharsium@catharsium`.

De skills heten dan `catharsium:<skill>`. Losse skills gebruiken kan ook: zet de skillmap in `~/.claude/skills/`.
Een nieuwe of verplaatste skill moet ook in `.claude-plugin/plugin.json` staan.

### Lifestyle

| Skill | Wat het doet |
|-------|--------------|
| [food](skills/Lifestyle/food/SKILL.md) | Houdt bij wat je eet en drinkt en rekent de voedingswaarden uit, met waarden van vooral ah.nl. Maakt van een nieuw gerecht een recept-PDF, die `groceries` ook kan lezen. |
| [groceries](skills/Lifestyle/groceries/SKILL.md) | Zet gerechten uit je eigen recept-PDF's en losse producten in je mandje op ah.nl. Telt ingrediënten over alle gerechten op, kiest de verpakking die het beste past en onthoudt je antwoorden. Bestelt en betaalt niet. |
| [groceries-analysis](skills/Lifestyle/groceries-analysis/SKILL.md) | Leest je eerdere bestellingen op ah.nl en berekent wat je vaak koopt, in welke maat en hoe snel het opgaat. `groceries` gebruikt die cijfers. |
| [bloeddruk-bijwerken](skills/Lifestyle/bloeddruk-bijwerken/SKILL.md) | Zet nieuwe foto's van je bloeddrukmeter in je gezondheidsmap, leest de waarden af en werkt je logboek bij. Voorganger van `update-camera-roll`, dat dit ook doet; gebruik er één van de twee. |

### Administration

| Skill | Wat het doet |
|-------|--------------|
| [update-camera-roll](skills/Administration/update-camera-roll/SKILL.md) | Verplaatst telefoonfoto's van de cloud naar je eigen opslag en sorteert ze: foto's van de bloeddrukmeter gaan het logboek in, foto's van eten en drinken naar een map per jaar. |
| [archive-superseded-package-mails](skills/Administration/archive-superseded-package-mails/SKILL.md) | Archiveert pakketmails in Gmail zodra er een nieuwere status is of het pakket is bezorgd. Verwijdert niets. |

### Development

| Skill | Wat het doet |
|-------|--------------|
| [implement-jira-task](skills/Development/implement-jira-task/SKILL.md) | Voert een taak zelfstandig uit tot een pull request in Azure DevOps die klaar is om te mergen, zonder te mergen. Legt een code-reviewtaak en de gemaakte keuzes vast in Jira. |
| [story-status](skills/Development/story-status/SKILL.md) | Zoekt je open pull requests voor een Jira-story, bepaalt per PR welke reviewcomments je nog moet oppakken en wie een seintje moet krijgen, en loopt ze één voor één met je door. Duidelijke comments handelt hij zelf af; voor keuzes krijg je de context en een advies. |
| [todo](skills/Development/todo/SKILL.md) | Eén overzicht van je open werk in Azure DevOps en Jira: je eigen PR's en waar ze op wachten, of er een code-reviewtaak voor bestaat, de reviews die jij nog moet doen, en je Jira-taken met wat er niet klopt tussen taakstatus en PR. Daarna kun je een stap laten uitvoeren. |

### Zonder categorie

| Skill | Wat het doet |
|-------|--------------|
| [unslop](skills/unslop/SKILL.md) | Haalt AI-schrijfpatronen uit Engelse en Nederlandse tekst en geeft hem een menselijke toon. Overgenomen van [Lauren Tan](https://github.com/poteto/noodle) (MIT), met Nederlandse woordenlijsten erbij. |
| [update-3d-printing-queue](skills/update-3d-printing-queue/SKILL.md) | Zoekt bij elke opdracht in je printwachtrij het gesliceerde bestand en neemt de geschatte printtijd over. |

Wat per persoon of organisatie verschilt (mappen, URL's, MCP-tools, beperkingen), staat niet in een skill maar in een
lokaal bestand `~/.claude/<skill>.local.md`. Elke skill die dat nodig heeft, heeft een
`<skill>.local.example.md` als voorbeeld. Bestanden `*.local.md` worden door git genegeerd.

## Licentie

[MIT](LICENSE)
