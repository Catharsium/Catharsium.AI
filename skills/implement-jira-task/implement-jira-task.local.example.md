# Lokale instellingen voor implement-jira-task

Kopieer dit bestand naar `~/.claude/implement-jira-task.local.md` en vul het in.
Dit bestand hoort niet in een openbare repo.

## Omgeving

- Repo's staan in: `<map, bijvoorbeeld /work>`
- Poorten voor een testserver: `<bijvoorbeeld 18080-18098>`
- Browser voor screenshots: `<bijvoorbeeld Chromium met --no-sandbox>`

## Azure DevOps

- Organisatie-URL: `https://dev.azure.com/<organisatie>`
- MCP-tools: `<bijvoorbeeld mcp__<server>__ado_get_pull_request, ado_create_pull_request, ...>`
- Pushen geweigerd (403): `<wat de gebruiker moet doen, bijvoorbeeld een PAT zetten>`

## Jira

- Jira-URL: `https://<organisatie>.atlassian.net`
- MCP-tools: `<bijvoorbeeld mcp__<server>__jira_get_issue, jira_create_issue, ...>`
- Beperkingen: `<bijvoorbeeld: alleen issues met label X zijn bereikbaar>`
- Subtaak maken: `<bijvoorbeeld: geen issueType meegeven, het subtaaktype wordt vanzelf gekozen>`
- Linktype tussen werktaak en code-reviewtaak: `<bijvoorbeeld relates to>`
