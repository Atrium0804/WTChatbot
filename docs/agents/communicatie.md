# Communication preferences (agent ↔ user)

How agents working in this repo communicate with the user. Pointer from `AGENTS.md`; the rules live here.

## Language

- Respond in the language of the user's last message. The repo and its docs are Dutch; the user mixes Dutch and English, so follow their lead per message rather than switching mid-conversation.
- The user is a non-native speaker: use plain sentences, short paragraphs, and explain any technical term at first use. Never make the user feel ignorant for asking what a term means.

## Terminology

- Use the canonical terms from `GLOSSARY.md` exactly. If the user uses a term that conflicts with the glossary, flag it and ask which meaning is intended — do not silently guess ("Your glossary defines X as …, you seem to mean Y — which is it?").
- When the user signals a message did not land (`/wait-what` or an explicit "I don't get it"), re-pitch the same content in plain language with the GLOSSARY vocabulary, as if explaining to a colleague from another IT discipline. Do not repeat the same wording louder.

## Facts vs decisions

- Finding facts (code, files, configs, issues) is the agent's job. Never ask the user for something the agent can look up.
- Decisions are the user's. Ask one decision at a time, with a recommended answer, and wait.

## In writing (docs, issues, PRs)

- Docs follow `docs/DOCUMENTATION_GUIDE.md`, including its audience rules: readers may be unfamiliar with AI and app techniques — explain concepts, link to GLOSSARY/explanation pages.
- Issues and PR bodies follow the repo's existing Dutch style; link decisions to the ADR or issue that carries them.
