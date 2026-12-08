---
description: Run the Event OS multi-agent team on an event - new event, approval pack, deck, inbox, re-sync after a number change, or status.
---

# Event Command

Hands an event request to the `event-orchestrator` agent, which follows the
`event-os` skill and routes work to `event-finance`, `event-creative`, and
`event-ops`.

## When to Use

- `/event baru <nama event>` - start a new event folder and brief.
- `/event approval <slug>` - build or refresh the approval pack.
- `/event deck <slug> <tujuan>` - build a deck for the event.
- `/event inbox <slug>` - triage the event's email and draft replies.
- `/event ubah <slug> <perubahan>` - apply a number change and re-sync all
  outputs.
- `/event status [slug]` - status of one or all events.

## How It Works

1. Parse the sub-command and event slug from `$ARGUMENTS`; if the slug is
   new, the orchestrator creates `events/<slug>/`.
2. The orchestrator reads the private `event-os.config.yaml` and the event
   memory, plans deliverables, and dispatches specialists.
3. Outbound messages stay as drafts until the user approves each one.
4. The reply is in Indonesian: outcome, links, open placeholders.

## Examples

```
/event baru Demo Fest 2027, 30 Apr - 2 Mei 2027, Hall A, sharing 60:40
/event approval demo-fest-2027
/event ubah demo-fest-2027 diskon venue jadi 65%
/event status
```
