"""Kennis en retrieval (v2-4, #171): app-zijdse FTS5 over het eigen corpus.

Zie docs/explanation/componentkaart.md — `knowledge/` is het v2-doel voor
corpus + retrieval. De documenten-pipeline (`scripts/clean_pdf.py`,
`knowledge-documents/`) blijft ongewijzigd; deze module bouwt alleen de
FTS5-index en de zoekfunctie, los van de LLM.
"""
