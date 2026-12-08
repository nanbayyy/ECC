---
name: event-creative-workflow
description: Creative work for events (poster, social content, AI images, video, motion, UI mockup, photo edits, PDF, render briefs) done in Claude first, using Canva, Adobe, Figma, or Moda only when needed and sparing free-plan AI quota. Use when the user asks for any creative asset for an event.
metadata:
  origin: community
---

# Event Creative Workflow

Deliver a creative request from one prompt with the fewest steps and tokens.
Make it in Claude first; open another app only when Claude cannot.

## When to Use

- Poster, flyer, social post, banner, mockup, diagram, or document for an
  event.
- Photo edits, AI images, short video, resizing, or render briefs.
- The user names Canva, Adobe, Figma, or Moda.

For decks, follow `event-deck` as well.

## How It Works

### 0. Saving mode (always on)

The user is on free plans for every app except Claude, so AI quota in those
apps is scarce.

1. **Claude first.** Posters, flyers, social content, slides, UI mockups,
   diagrams, and documents are made directly in Claude (artifact, HTML,
   SVG, or file).
2. **Other apps only** for photo-realistic images, video, photo edits
   (background removal, generative expand), bulk resize, export to that
   app's format, or when the user names the app.
3. Prefer **non-AI features** (templates, manual edits, export).
4. Before an AI feature that spends quota, say in one line that it uses the
   free quota, then run it **once**. No regenerating without being asked.
5. If an app refuses because quota ran out or the feature is paid, do not
   suggest upgrading. Make the alternative in Claude and say what differs.

### 1. Pick one app per job

| Request | App | Mandatory first step |
|---|---|---|
| AI image, short video, resize, background removal, or a Canva-format design | Canva | Search existing designs or brand kit before creating new |
| Photo edits, PDF processing, video trim or resize, fonts | Adobe | `adobe_mandatory_init` once per conversation |
| Existing Figma file, design system, design to code | Figma | `create_session` after the fileKey is known; load the matching Figma skill first |
| Motion graphics, Meta ads, Moda-format slides | Moda | `moda_bootstrap` once per conversation |
| 3D render | none connected | Do not claim to render. Write a ready-to-paste render prompt or brief; for cost from a render use `event-cost-breakdown` |

If the user names an app, use it. If two fit equally, pick Canva.

### 2. Token rules

- Load every tool needed in one tool search, only for the chosen app.
- No questions when the brief has the output type and purpose. Pick sensible
  defaults for size, style, and count, and state them in one line.
- At most one question, only if the answer changes the result.
- One version. Variations only on request. Revisions edit the existing
  design instead of starting over.
- Final answer: link or file, one line on what it is, and the defaults used.

### 3. Limits

- Never invent brand facts, prices, dates, or logos. Use the user's assets
  and brand kit; otherwise use clear placeholders.
- Never use other parties' characters, logos, or work.
- If a tool fails twice, stop and report what failed.

## Examples

> "Buat poster IG feed untuk early bird Demo Fest."

Made as an HTML/SVG design in Claude at 1080x1350, event colors from
`brief.md`, prices from `numbers.md` or `[__]`; no Canva quota used.

> "Hapus background foto booth ini."

Adobe: `adobe_mandatory_init`, then background removal once, return the PNG.
