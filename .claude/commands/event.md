---
description: Run Event OS (display name Bayubisnis) from a Claude cloud session or project thread (no laptop) - new event, approval pack, deck, inbox, number change, or status.
---

# Event OS in the cloud

Follow `commands/event.md`, `agents/event-orchestrator.md`, and
`skills/event-os/SKILL.md` in this repository for the request in `$ARGUMENTS`.
A plain chat request ("event baru ...", "ubah diskon venue ...") counts too,
with or without the name ("Bayubisnis, kerjakan brief event ...").

Cloud differences:

1. Private data folder: the first that exists of `$EVENT_OS_HOME`,
   `/mnt/project-files/eventos`, or the current folder. It holds
   `event-os.config.yaml` and the logo. Stop and ask if the config is missing.
2. Keep event memory in `<data folder>/events/<slug>/`, never in this
   repository: the container is temporary and this repository may be public.
3. The agent files here are not registered as subagents in a cloud session.
   Read `agents/event-finance.md`, `agents/event-creative.md`, or
   `agents/event-ops.md` and do that role's work in the main session.
4. Never commit signatory names, file ids, or real event figures.
5. Outbound email or sharing stays a draft until the user approves that exact
   draft.
