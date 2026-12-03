"""De enkele v2-agent: systeemprompt uit een apart promptbestand.

Tracer bullet (#169): placeholder-prompt; de sturende systeemprompt met
bronvolgorde en corpus-tools volgt in v2-5 (#172). Prompts staan in aparte
bestanden, niet als lange strings in de code (CODING_PRINCIPLES.md).
"""

from functools import lru_cache
from pathlib import Path

PROMPT_PATH = Path(__file__).parent / "prompts" / "agent-system.md"


@lru_cache(maxsize=1)
def system_prompt() -> str:
    """Lees de systeemprompt van de agent uit het promptbestand (eenmalig)."""
    return PROMPT_PATH.read_text(encoding="utf-8")
