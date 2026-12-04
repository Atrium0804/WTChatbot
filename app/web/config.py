"""Configuratie via environment variables.

Secrets (MISTRAL_API_KEY) staan alleen in .env op de server — nooit in git.
Zonder MISTRAL_API_KEY/MISTRAL_AGENT_ID draait de app in stub-mode (offline
development en tests).

Laadt `.env` (override=False): de environment wint, zodat docker/CI env-vars
direct kunnen injecteren.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent  # app/-root: data/, static/ en debug.html


load_dotenv()

MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")
MISTRAL_AGENT_ID = os.environ.get("MISTRAL_AGENT_ID", "")
# Mistral API-endpoints. Alleen /v1/chat/completions bestaat op de EU-endpoint
# (api.eu.mistral.ai; geverifieerd 2026-12-04: agents/conversations/libraries/
# web-filters zijn daar 404). Daarom: chat completions (v2-adapter + intake) gepind
# op de EU, zodat prompts/antwoorden de EU niet verlaten (AVG); de legacy v1
# platform-API's (conversations/agents) blijven op de US-endpoint.
MISTRAL_CONVERSATIONS_URL = os.environ.get(
    "MISTRAL_CONVERSATIONS_URL", "https://api.mistral.ai/v1/conversations"
)
# Chat Completions API voor de light-model intake (#91) en de v2-adapter (#170)
MISTRAL_CHAT_COMPLETIONS_URL = os.environ.get(
    "MISTRAL_CHAT_COMPLETIONS_URL", "https://api.eu.mistral.ai/v1/chat/completions"
)

# Expert-agent-ids voor direct-to-expert (#88/#91); leeg = niet
# geconfigureerd, dan start de conversatie altijd bij de router.
MISTRAL_AGENT_ID_KNWU = os.environ.get("MISTRAL_AGENT_ID_KNWU", "")
MISTRAL_AGENT_ID_REGIO = os.environ.get("MISTRAL_AGENT_ID_REGIO", "")
MISTRAL_AGENT_ID_CLUB = os.environ.get("MISTRAL_AGENT_ID_CLUB", "")
MISTRAL_AGENT_ID_ARCHIEF = os.environ.get("MISTRAL_AGENT_ID_ARCHIEF", "")
MISTRAL_AGENT_ID_VERZET = os.environ.get("MISTRAL_AGENT_ID_VERZET", "")
EXPERT_AGENT_IDS = {
    "knwu": MISTRAL_AGENT_ID_KNWU,
    "regio": MISTRAL_AGENT_ID_REGIO,
    "club": MISTRAL_AGENT_ID_CLUB,
    "archief": MISTRAL_AGENT_ID_ARCHIEF,
    "verzet": MISTRAL_AGENT_ID_VERZET,
}

# Light-model intake (#91): klein model, drempel voor direct-to-expert.
MISTRAL_INTAKE_MODEL = os.environ.get("MISTRAL_INTAKE_MODEL", "mistral-small-latest")
INTAKE_TIMEOUT = int(os.environ.get("INTAKE_TIMEOUT", "30"))
INTAKE_CONFIDENCE_THRESHOLD = float(os.environ.get("INTAKE_CONFIDENCE_THRESHOLD", "0.8"))

# Mistral weigert prompt_cache_key bij agent-conversaties (422 "model required"),
# dus standaard uit. Alleen zetten als de API het voor agents accepteert (#88 besluit 6).
PROMPT_CACHE_KEY = os.environ.get("PROMPT_CACHE_KEY", "")

DATABASE_PATH = os.environ.get("DATABASE_PATH", str(BASE_DIR / "data" / "wtchat.db"))
LOCAL_DEBUG_TRACES = os.environ.get("LOCAL_DEBUG_TRACES", "").lower() in ("1", "true")

# v2-cutover (ADR-0011, #167/#169): FLOW=v1 is de bestaande Mistral-platform-flow,
# FLOW=v2 de eigen turn-loop met provider-adapter. Ongeldige waarde = hard falen.
FLOW = os.environ.get("FLOW", "v1")
if FLOW not in ("v1", "v2"):
    raise ValueError(f"FLOW moet 'v1' of 'v2' zijn, niet {FLOW!r}")
# Iteratieplafond van de v2-turn-loop: maximaal aantal chat()-calls per beurt
# (inclusief tool-rondes), begrenst kosten en latency (#167 user story 26).
TURN_MAX_ITERATIONS = int(os.environ.get("TURN_MAX_ITERATIONS", "5"))
if TURN_MAX_ITERATIONS < 1:
    raise ValueError(f"TURN_MAX_ITERATIONS moet >= 1 zijn, niet {TURN_MAX_ITERATIONS}")

# v2 LLM-adapter (ADR-0011, #170): plain Chat Completions via llm/mistral/.
# Model en reasoning staan in de omgeving, zonder codewijziging te tunen
# (productie: mistral-large-4 met reasoning 'low'; 'medium' is de zwaardere stand —
# zonder reasoning_effort redeneert Mistral Large 4 op 'high', ruim een minuut trager, #144).
LLM_MODEL = os.environ.get("LLM_MODEL", "mistral-large-4")
LLM_REASONING = os.environ.get("LLM_REASONING", "low")
if LLM_REASONING not in ("low", "medium"):
    raise ValueError(f"LLM_REASONING moet 'low' of 'medium' zijn, niet {LLM_REASONING!r}")
# Read-timeout van de streaming chat-call (connect-timeout staat vast op 10s).
LLM_TIMEOUT = int(os.environ.get("LLM_TIMEOUT", "180"))
if LLM_TIMEOUT < 1:
    raise ValueError(f"LLM_TIMEOUT moet >= 1 zijn, niet {LLM_TIMEOUT}")

# v2 knowledge (ADR-0011, #171/#172): pad naar de FTS5-index-database en naar de
# corpus-root (knowledge-documents/). Bij FLOW=v2 bouwt de app bij het opstarten
# de index (opnieuw) op als de vingerafdruk wijkt (knowledge/index.py).
# In docker is de corpus als read-only volume gemount (docker-compose.yml) en
# staat KNOWLEDGE_CORPUS_ROOT op /srv/knowledge-documents.
KNOWLEDGE_DB_PATH = os.environ.get("KNOWLEDGE_DB_PATH", str(BASE_DIR / "data" / "knowledge-fts.db"))
KNOWLEDGE_CORPUS_ROOT = os.environ.get(
    "KNOWLEDGE_CORPUS_ROOT", str(BASE_DIR.parent / "knowledge-documents")
)

MAX_QUESTION_LENGTH = int(os.environ.get("MAX_QUESTION_LENGTH", "1000"))
RATE_LIMIT_PER_HOUR = int(os.environ.get("RATE_LIMIT_PER_HOUR", "20"))
RATE_WINDOW_SECONDS = 3600
FEEDBACK_RETENTION_DAYS = int(os.environ.get("FEEDBACK_RETENTION_DAYS", "30"))
# Bij duim-omlaag slaan we de laatste FEEDBACK_HISTORY_TURNS turns (vraag/antwoord)
# op als feedbackgeschiedenis, naast de losse question/answer-kolommen (laatste turn).
FEEDBACK_HISTORY_TURNS = int(os.environ.get("FEEDBACK_HISTORY_TURNS", "10"))
# Max tekens per opgeslagen tekstveld (toelichting én per turn in de feedbackgeschiedenis).
FEEDBACK_MAX_TEXT_LENGTH = int(os.environ.get("FEEDBACK_MAX_TEXT_LENGTH", "2000"))

# v2 conversation-store (v2-6, #173; ADR-0011): alle beurten van een gesprek in de
# eigen SQLite, purge op gespreksniveau. Korter dan de feedback-retentie (30): een
# gesprek leeft maar één browsersessie (de GUI bewaart conversation_id niet), dus
# twee dagen dekt ruim alle vervolgvragen — minder gespreksinhoud in de database.
CONVERSATION_RETENTION_DAYS = int(os.environ.get("CONVERSATION_RETENTION_DAYS", "2"))
if CONVERSATION_RETENTION_DAYS < 1:
    raise ValueError(f"CONVERSATION_RETENTION_DAYS moet >= 1 zijn, niet {CONVERSATION_RETENTION_DAYS}")

# Retentie mag niet afhangen van feedback-POST's: de purge-lus draait naast de
# purge bij opstarten en bij elke feedback-POST ook periodiek, voor beide stores.
PURGE_INTERVAL_SECONDS = int(os.environ.get("PURGE_INTERVAL_SECONDS", "3600"))
if PURGE_INTERVAL_SECONDS < 1:
    raise ValueError(f"PURGE_INTERVAL_SECONDS moet >= 1 zijn, niet {PURGE_INTERVAL_SECONDS}")

# Iframe-embed is post-MVP: 'self' volstaat. Post-MVP verbreden naar de
# clubsite-origin (frame-ancestors 'self' https://wtcwoerden.nl ...) en geen
# X-Frame-Options sturen — zie issue #14.
FRAME_ANCESTORS = os.environ.get("FRAME_ANCESTORS", "'self'")
