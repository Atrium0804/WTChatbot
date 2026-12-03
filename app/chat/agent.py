"""De enkele v2-agent: sturende systeemprompt uit een apart promptbestand.

Sinds v2-5 (#172) is dit de ene sturende systeemprompt (gedestilleerd uit de
v1 router-/expert-prompts): prompt steering stuurt de agent naar de juiste
corpus-tool volgens de bronvolgorde (zie chat/tools.py). Prompts staan in
aparte bestanden, niet als lange strings in de code (CODING_PRINCIPLES.md).
"""

from functools import lru_cache
from pathlib import Path

PROMPT_PATH = Path(__file__).parent / "prompts" / "agent-system.md"


@lru_cache(maxsize=1)
def system_prompt() -> str:
    """Lees de systeemprompt van de agent uit het promptbestand (eenmalig)."""
    return PROMPT_PATH.read_text(encoding="utf-8")
