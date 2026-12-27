---
name: event-os
description: Multi-agent operating system for an event organizer. Routes one event brief to finance, creative, and operations specialist agents, keeps per-event memory files, and gates every outbound message behind the user's approval. Use when the user asks to run, plan, budget, approve, pitch, or report on an event end to end.
metadata:
  origin: community
---

# Event OS

A small team of agents that runs the paperwork of an event business: budget
approval, cost breakdowns, decks, creative assets, and the email that moves
them. The orchestrator owns the event; specialists own one kind of output.

Default language for every output is Indonesian (Bahasa Indonesia) with a
professional tone, unless the user writes in another language. Number format:
`Rp 2.000.000.000`, `Rp 1,9 M`, `12.500 pengunjung`.

## When to Use

- The user starts a new event ("event baru", "buatkan approval", "budget
  event", "deck sponsor") and expects several outputs to stay consistent.
- A number changes (venue discount, leased space, sponsor price) and every
  document that quotes it must be updated together.
- The user wants a status of one event or all running events.
- The user asks for post-event reporting (recap deck, final P&L).

Do not use it for one-off creative requests with no event context; use
`event-creative-workflow` directly.

## How It Works

### Team

| Agent | Owns | Skills it loads |
|---|---|---|
| `event-orchestrator` | event memory, routing, consistency, final hand-off | `event-os` |
| `event-finance` | cost breakdown, approval workbook, PDF attachment, memo | `event-cost-breakdown`, `event-business-approval` |
| `event-creative` | decks, posters, social, render briefs | `event-deck`, `event-creative-workflow` |
| `event-ops` | Gmail triage, drafts, Drive filing, deadlines | `google-workspace-ops`, `email-ops`, `operator-approval-loop` |

The orchestrator role runs in the main session (started by `/event`),
because subagents cannot start other subagents; the three specialists run
as subagents. Specialist frontmatter lists connector servers by their
claude.ai names (`mcp__Gmail`, `mcp__Google_Sheets`, ...); rename them to
match `/mcp` on another install.

The orchestrator never produces a finance table or a design itself. It writes
the brief, calls the specialist, then checks the result against event memory.

### Event memory

One folder per event, at `events/<slug>/` in the working folder (or the
project memory store when no folder is connected). `<slug>` is lowercase with
hyphens, for example `demo-fest-2027`.

| File | Holds | Written by |
|---|---|---|
| `brief.md` | name, dates, venue/hall, partner, P&L sharing, audience, links to source files | orchestrator |
| `numbers.md` | single source of truth: revenue lines, expense totals per category, venue scenario, injection, BEP | finance |
| `status.md` | checklist per deliverable with state `todo / draft / review / approved / sent` and owner | orchestrator |
| `decisions.md` | dated decisions by the user or management ("pakai skema 1 hall", "diskon venue 60%") | orchestrator |
| `outputs.md` | links to every Sheet, Doc, PDF, deck, and email draft, with version date | every agent |

Rules:

1. Read `brief.md`, `numbers.md`, and `decisions.md` before any work on the
   event. Never quote a number that is not in `numbers.md` or in a source file
   the user gave; mark it `[__]` instead.
2. When a number changes, finance updates `numbers.md` first, then the
   orchestrator lists every output in `outputs.md` that quotes it and sends
   each owner a re-sync task. The event is not "done" until all are re-synced.
3. A decision by management is appended to `decisions.md` with date and
   source; options not chosen are archived, never deleted.

### Routing

| Request | Route |
|---|---|
| Budget from a render or operational plan | finance → `event-cost-breakdown` |
| "Standard approval", P&L, cashflow, memo direksi | finance → `event-business-approval` |
| Deck sponsor, pitch, recap, konsep, briefing | creative → `event-deck` |
| Poster, social, foto, video, render brief | creative → `event-creative-workflow` |
| Inbox triage, reply drafts, send attachments, file to Drive | ops |
| "Status event X", "apa yang belum selesai" | orchestrator reads `status.md` |

Run independent specialists in parallel (for example the sponsor deck and the
expense sheet), and sequential when one needs the other's numbers (approval
before memo, memo before email).

### Approval gate

- Anything that leaves the user's account (email send, Drive share, comment
  to a vendor) is drafted first and shown to the user. Send only after the
  user says so in words for that exact draft. Follow `operator-approval-loop`.
- Internal files the user owns (new Sheet, Doc, deck) may be created without
  asking; report the link.
- Never invent signatories, prices, sponsor names, or dates.

### Organization config

`agent.display_name` is optional: the name the team uses with the user. File
names, agent ids, and the `/event` command stay the same.

Organization data (signatories, reference file ids, logo, memo addressee,
standard percentages) is private and lives outside this repository, in a
local `event-os.config.yaml` copied from
`skills/event-business-approval/config.example.yaml`, or in the user's private
Claude skill. Agents read it at the start of a run and stop with a clear
message if a required key is missing.

## Examples

**New event from a brief**

> "Event baru: Demo Fest 2027, 30 Apr - 2 Mei 2027, Hall A, partner X, sharing
> 60:40. Ini render booth dan plan operasional. Buatkan standard approval dan
> deck sponsor."

1. Orchestrator creates `events/demo-fest-2027/` with `brief.md` and a
   `status.md` of six deliverables.
2. In parallel: finance runs `event-cost-breakdown` from the render and plan;
   creative outlines the sponsor deck with `[__]` for prices.
3. Finance builds the approval workbook and writes `numbers.md`.
4. Creative fills deck prices from `numbers.md`.
5. Finance builds the PDF attachment and memo; orchestrator checks every
   memo number against `numbers.md`.
6. Ops drafts the email to the approvers with PDF and memo attached and
   waits for the user's go.

**Number change**

> "Diskon venue jadi 65%."

Finance updates the venue calculation and `numbers.md`; orchestrator re-syncs
the expense sheet, P&L, cashflow, PDF, memo, and deck, then reports the new
profit per party in one line.
