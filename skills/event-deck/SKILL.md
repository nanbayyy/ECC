---
name: event-deck
description: Event presentations that feel designed for one talk - strong visuals, many images, little well-set text, and a style preset chosen from the deck's purpose (pitch, recap, creative concept, internal report, operational briefing). Use when the user asks for a deck, slides, pitch, or sponsor proposal for an event.
metadata:
  origin: community
---

# Event Deck

A deck that looks made for one presentation, not a template. Visual first,
short text, consistent system.

## When to Use

- Sponsor or exhibitor pitch, proposal, or rate card.
- Post-event recap or documentation.
- Creative concept (booth, theme, moodboard).
- Internal finance or approval presentation.
- Operational briefing (rundown, floor plan, SOP).

## How It Works

### 0. Save effort

- Follow saving mode in `event-creative-workflow`: build the deck in Claude
  (HTML slides or artifact). PPTX only when the user says PowerPoint/.pptx.
  Canva, Google Slides, or Moda only when named.
- At most one question, only when purpose or audience cannot be guessed.
  State defaults in one line. One version; revisions edit only the slides
  asked for.
- When given an old deck or reference, take its style (color, type, mood)
  and tidy it with the rules below. Never copy another party's design.

### 1. Style preset from purpose

| Preset | When | Visual direction | Type (title + body) |
|---|---|---|---|
| Pitch / proposal | selling packages to clients or sponsors | bold; full-bleed photo or render cover, big numbers, package cards | Space Grotesk + Inter |
| Recap | post-event report | photo dominant, grid gallery, result numbers, real quotes | Bebas Neue + Manrope |
| Creative concept | booth concept, event theme, moodboard | magazine style, big photos, color swatches, generous space | Fraunces + DM Sans |
| Internal report | finance, approval, management | clean, data first, charts, few images | Plus Jakarta Sans + Inter |
| Ops briefing | rundown, floor plan, SOP | very legible, timeline, SVG plan, icons | IBM Plex Sans + IBM Plex Mono |

An organizer design system (colors, type, logo) overrides the preset; the
preset then only gives layout and mood. Without one, build the palette from
the subject: 1 dark, 1 light, 1-2 accents. Avoid generic corporate blue.

### 2. Story before design

- Outline first. Each title is a conclusion, not a label: "Paket Gold tampil
  di 3 titik utama venue", not "Paket Gold".
- One idea per slide; body text at most ~40 words; detail goes to speaker
  notes.
- Flow: cover, context/problem, core (3-5 parts with dividers), proof and
  numbers, next steps, close.
- Language follows the audience (default Indonesian). Numbers: Rp 1,2 M;
  12.500 pengunjung. Any number, name, or quote not given: `[__]`. Prices
  come from `events/<slug>/numbers.md`.

### 3. Image sources (in order, stop when enough)

At least 60% of slides carry a visual anchor (photo, render, SVG, big number,
diagram).

1. Files from the user in the conversation.
2. The user's files in connected apps (Drive search by event, venue, or
   client plus "foto", "render", "dokumentasi", "logo"). Name the files used.
3. Code-made visuals: gradients, grain, geometric patterns, duotone or brand
   overlay on the user's photos, focal crops, blurred backgrounds.
4. Inline SVG: icons, diagrams, simple floor plans, flat illustrations.
5. AI photo-real images only when needed and no user photo exists, via
   `event-creative-workflow` (state the quota, generate once, max 1-2 per
   deck).

Never: other parties' logos or work, public figures, web images without
rights. When nothing fits, a sized placeholder box ("[Foto booth hari ke-1]")
listed in the hand-off.

### 4. Layout library (vary per slide)

Cinematic cover; chapter divider with a huge number; statement (72-96px);
big numbers (120-200px); split photo/text; asymmetric gallery; cards (3-4);
timeline/rundown; comparison table (max 5x4, one highlighted column);
full-bleed diagram or plan; quote (only real ones); closing CTA.

The same layout at most twice in a row; a "breathing" slide every 3-4
slides; alternate light, dark, and accent backgrounds.

### 5. Type and composition

- 4-5 sizes (for example 160 / 88 / 56 / 32 / 24 px); emphasis with weight
  or accent color.
- Content titles left-aligned at the same position; center only cover and
  statements. 12-column grid, asymmetric splits (7/5, 8/4).
- Text over photos always on a gradient or color block. Photos may bleed.
- Avoid: more than 4 bullets, mixed icon styles, all-white slides, label
  titles, rainbow gradients, long centered paragraphs.
- Motion: subtle fade/rise, staggered, done within 1 second.

### 6. Check before hand-off

Titles are messages; >=60% visual anchors; no body over 40 words; no layout
more than twice in a row; one palette, one type pair, one scale; every
number or quote from the user or `[__]`; text over photos is legible.
Preview only risky slides (text on photo, gallery, diagram).

### 7. Hand-off

Deck link plus one line naming the preset, fonts, and image sources, then
the list of placeholders to fill.

## Examples

> "Buat deck sponsor Demo Fest 2027, 10 slide."

Preset Pitch (Space Grotesk + Inter); cover from the user's venue render;
package cards with prices from `numbers.md`; audience numbers as `[__]`
until the user provides them.
