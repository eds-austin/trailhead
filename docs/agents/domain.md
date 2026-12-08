# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`GLOSSARY.md`** at the repo root: the shared vocabulary.
- **`docs/DECISIONS.md`**: why things are the way they are. Read the sections that touch the area you're about to
  work in (the phase sections, and "Changes after release" for everything since).
- **`docs/PLAN.md`**: the spec, when you need what a feature was meant to do.

This repo keeps no `docs/adr/` folder: `docs/DECISIONS.md` plays the role of the ADRs. Wherever a skill says "ADR",
read it as an entry in that file.

If a file is missing, **proceed silently**. Don't flag its absence; don't suggest creating it upfront.

## Recording decisions

A new design decision goes in `docs/DECISIONS.md` under "Changes after release", as a short bullet with its reason.
Never create `docs/adr/` or numbered ADR files. New terms go in `GLOSSARY.md`.

## File structure

Single-context repo:

```
/
├── GLOSSARY.md
├── docs/
│   ├── DECISIONS.md
│   └── PLAN.md
└── src/trailhead/
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the
term as defined in `GLOSSARY.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project
doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag decision conflicts

If your output contradicts a recorded decision, surface it explicitly rather than silently overriding:

> _Contradicts DECISIONS.md (Phase 2: no quote yet → value equals cost basis), but worth reopening because…_
