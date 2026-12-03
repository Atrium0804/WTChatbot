## Conventions

Follow [CODING_PRINCIPLES.md](CODING_PRINCIPLES.md) for all code and [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution workflow. Write documentation per [docs/DOCUMENTATION_GUIDE.md](docs/DOCUMENTATION_GUIDE.md) (Diátaxis), using the `write-documentation` skill.

Werk op een featurebranch, nooit op `main`. Maak niet zelfstandig een eigen branch aan — vraag de gebruiker eerst of de huidige branch gebruikt kan worden. `main` is op GitHub een protected branch: altijd via pull request (geen directe push, geen merge commits op `main`). Maak zelf geen worktrees aan: zie [Werkwijze per agentsessie](CONTRIBUTING.md#werkwijze-per-agentsessie).

Adviseer voor je aan een issue begint de flow (grill → implement of to-spec → to-tickets) en het modelformaat: zie [Flowkeuze per issue](CONTRIBUTING.md#flowkeuze-per-issue).

## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues on this repo (Atrium0804/WTChatbot) via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles, each label string equal to its name: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### Communicatie

Agent-communicatie met de gebruiker (taal van het bericht volgen, non-native speaker, canonieke GLOSSARY-termen, `/wait-what` her-vertellen): zie `docs/agents/communicatie.md`.

### Architectuur

Bij elke wijziging in `app/` of v2-werk: raadpleeg eerst de [componentkaart](docs/explanation/componentkaart.md) — de zeven componenten, hun interfaces en het hergebruik/verbeteren/rebuild-verdict; de v2-doelstelling staat in [ADR-0011](docs/adr/0011-v2-een-agent-app-zijdse-orkestratie.md) en de open besluiten in issue #162.

Maak of wijzig je een package in `app/` (nieuw component of interface-wijziging)? Werk dan in dezelfde PR ook de per-package reference-pagina in `docs/reference/` bij (template: doel, publieke interface, werking, tests, links — zie [knowledge.md](docs/reference/knowledge.md) als voorbeeld) en link ernaar vanuit de componentkaart.
