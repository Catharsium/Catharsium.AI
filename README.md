# Catharsium.AI

Mijn eigen hulpmiddelen voor werken met AI, vooral met Claude Code.

## skills

Claude Code-skills. Zet een skillmap in `~/.claude/skills/` om hem te gebruiken.

| Skill | Wat het doet |
|-------|--------------|
| [implement-jira-task](skills/implement-jira-task/SKILL.md) | Voert een taak zelfstandig uit tot een pull request in Azure DevOps die klaar is om te mergen, zonder te mergen. Legt een code-reviewtaak en de gemaakte keuzes vast in Jira. |

Wat per organisatie verschilt (URL's, MCP-tools, beperkingen), staat niet in een skill maar in een
lokaal bestand `~/.claude/<skill>.local.md`. Elke skill die dat nodig heeft, heeft een
`<skill>.local.example.md` als voorbeeld. Bestanden `*.local.md` worden door git genegeerd.

## Licentie

[MIT](LICENSE)
