# Draai de chatbot lokaal

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Deze tutorial zet een werkende kopie van de chatbot op je eigen computer, zonder API-key
en zonder kosten: in **stub-mode** geeft de app een duidelijk gemarkeerd voorbeeldantwoord.
Handig om de code te verkennen, tests te draaien of zonder risico te experimenteren.

## Benodigdheden

- Python 3.11+ (check met `python --version`)
- Git, om de repo te clonen
- Windows: PowerShell

## Stappen

1. **Clone de repo** en ga erheen:

   ```powershell
   git clone https://github.com/Atrium0804/WTChatbot.git
   cd WTChatbot
   ```

2. **Maak een virtuele omgeving** en installeer de Ontwikkel-afhankelijkheden:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r app/requirements-dev.txt
   ```

3. **Draai de testsuite** (100% offline, geen API-key nodig). Alles moet groen zijn:

   ```powershell
   pytest -q
   ```

4. **Start de webserver** in stub-mode (geen `MISTRAL_API_KEY` in de omgeving, dus de
   app draait offline):

   ```powershell
   cd app
   uvicorn web.main:app --reload --port 8000
   ```

5. **Open http://localhost:8000/** in je browser en stel een vraag. Je krijgt een
   antwoord dat begint met een duidelijke `[STUB]`-markering — dat is de stub-mode, geen
   echt AI-antwoord.

6. **Controleer de status-endpoints**: `http://localhost:8000/healthz` geeft aan of de
   app draait (in stub-mode meldt hij dat er geen API-key is).

## Wat je zag

- De app is een **webserver** (FastAPI) die een chatpagina serveert en de vragen naar de
  AI stuurt. Zonder API-key werkt alles behalve de echte AI-call.
- De tests draaien offline doordat alle AI-calls via één dunne laag gaan
  (`app/web/mistral_client.py`) die in tests wordt vervangen door een neplaag.

## Volgende stap

- Met een echte Mistral API-key in `app/.env` (`MISTRAL_API_KEY` + `MISTRAL_AGENT_ID`)
  krijg je echte antwoorden — zie `app/README.md`.
- Beheerders: zie [zet de app op de server](../how-to/zet-de-app-op-de-server.md) voor
  productie-deploy.
