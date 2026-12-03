# Zet de app op de server (deploy)

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Deze how-to beschrijft het deployen van de chatbot naar productie: nu de Synology NAS
achter NPM (ADR-0007), op termijn de VPS met Caddy (ADR-0002). Voorwaarden: je hebt
toegang tot de NAS (SSH) en een Mistral API-key.

## Voorwaarden

- Repo lokaal gecloned, op de juiste branch
- `scripts/deploy-nas.ps1` beschikbaar (Windows PowerShell)
- Een geldige `MISTRAL_API_KEY` voor de productie-workspace

## Stappen

1. **Dry-run eerst** — laat zien wat er gekopieerd zou worden, zonder iets te wijzigen:

   ```powershell
   .\scripts\deploy-nas.ps1
   ```

2. **Maak `.env` handmatig aan op de NAS** in `/volume1/docker/wtchatbot/` met:

   ```text
   MISTRAL_API_KEY=...
   MISTRAL_AGENT_ID=...
   MISTRAL_AGENT_ID_KNWU=...
   MISTRAL_AGENT_ID_REGIO=...
   MISTRAL_AGENT_ID_CLUB=...
   MISTRAL_AGENT_ID_ARCHIEF=...
   MISTRAL_AGENT_ID_VERZET=...
   ```

   De agent-ID's haal je op na `scripts/create_agents.py --apply` (zie
   [maak of update productie-agents](../how-to/maak-of-update-productie-agents.md)).
   `.env` wordt **nooit** gekopieerd of in git gezet — alleen jij maakt hem aan op de server.

3. **Deploy**: kopieer de app en herstart de container (de NAS buildt de image zelf):

   ```powershell
   .\scripts\deploy-nas.ps1 -Apply -Up
   ```

   Dit kan een paar minuten duren (build op de NAS).

4. **Controleer** dat de app draait:

   ```powershell
   curl https://chat.famstieltjes.nl/healthz
   ```

   Verwacht: HTTP 200 met een JSON-status. Bij `bereikbaarheid: false` is de Mistral API
   niet bereikbaar met de key in `.env` — controleer dan de key en de agent-ID's
   (een 404 code 3000 betekent: agent bestaat niet in de workspace van deze key).

5. **Stel de reverse proxy in** (eenmalig, in NPM): proxy host `chat.famstieltjes.nl` →
   `http://wtchatbot:8000` met HTTPS.

## Controle

- `GET /healthz` geeft 200 en meldt bereikbaarheid van de AI-provider.
- Stel in de browser één testvraag via `https://chat.famstieltjes.nl/` en controleer dat
  er een echt (geen `[STUB]`) antwoord komt.
- De secrets-scan in CI (gitleaks) moet groen blijven: geen keys in de repo.

## VPS (einddoel)

Op de VPS werkt het met `app/docker-compose.yml` (app + Caddy, automatische HTTPS via
`app/Caddyfile` op `wtchat.famstieltjes.nl`). Dezelfde `.env`-aanpak; Caddy regelt TLS.
Zie ADR-0002/ADR-0007 voor de afweging NAS vs VPS.
