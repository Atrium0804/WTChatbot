"""Mistral-adapters voor de provider-neutrale event-interface (ADR-0011).

`mistral/` is de eerste echte provider-adapter (#170): plain Chat Completions
met streaming. De Anthropic-adapter volgt ná de acceptatiegate, tegen dezelfde
seam.
"""

from llm.mistral.adapter import chat_completions_adapter

__all__ = ["chat_completions_adapter"]
