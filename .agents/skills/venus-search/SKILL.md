---
name: venus-search
description: Search Magellan radar in the VENUS repository, replay a previous survey, interpret a feature or update the checked 3D atlas. Use for VENUS searches, cross-agent handoffs and follow-up checks.
---

# VENUS search

Follow [AGENTS.md](../../../AGENTS.md) from the repository root. Read the [illustrated examples](../../../research/review/README.md) and [measurement protocol](../../../research/review/protocol.md). Respect the user's scope for downloads and publication.

1. Inspect both survey and review status files. Match old evidence by window, source hashes and method epoch. Read the relevant questions and lessons. Preserve missing values.
2. Use `python -m tools.survey next`. Coordinate slots across clones. For an authorized search, run the returned command for one batch. If a batch needs recovery, complete it first.
3. Keep the primary and opposite poses fixed. Keep template detections, directional stability, exploratory ranks, human interpretations and controls distinct. Record a new lesson when evidence changes the working interpretation.
4. Regenerate and verify the atlas with the commands in AGENTS.md. Report IDs, coverage delta, versions, counterexamples and the next discriminating test. Only claim publication after live verification.
