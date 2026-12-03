# Explanation

Achtergrond en samenhang: waarom het systeem werkt zoals het werkt. Zie de [documentatiegids](../DOCUMENTATION_GUIDE.md).

- [Hoe een vraag geroute wordt](vraag-routing.md) — de drie routes (`bypass` / `direct-<domein>` / `router`), welke modellen wanneer draaien, welke vragen Python zelf beantwoordt, met voorbeeldvragen per route
- [Componentkaart](componentkaart.md) — de zeven componenten met elk hun interface, de v2-doelstelling (ADR-0011) en het hergebruik/verbeteren/rebuild-verdict per component
- [Van vraag naar antwoord](van-vraag-naar-antwoord.md) — de hele pipeline van bericht tot antwoord, met waar state woont en de beheerworkflows op hoofdlijnen; voor beheerders met technische achtergrond zonder AI-voorkennis
- [Taalmodel en onderliggende technieken](taalmodel-en-technieken.md) — LLM, prompt, tokens, tools, RAG/FTS, streaming/SSE, agents vs v2, prompt caching, eval-set en latency uitgelegd
