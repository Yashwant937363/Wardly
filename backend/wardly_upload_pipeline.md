# Wardly Upload Pipeline (v1)

## Overview

The upload pipeline has two independent decision stages, each with its own
model, its own confidence checks, and its own user-clarification loop. They
are kept separate on purpose:

```text
Stage 1 — Preprocessing (Qwen)
  "What am I looking at, and can I route/crop it?"

Stage 2 — Analysis (existing clothing-analysis model)
  "What are this garment's detailed attributes?"
```

No single model is responsible for both routing and detailed attribute
extraction. This keeps each stage debuggable independently and avoids
front-loading analysis-level friction (fabric, occasion, etc.) onto every
upload before the crop is even confirmed.

Cutout/background removal (`rembg`, transparent PNG generation) is **not**
part of this pipeline yet. The only image manipulation performed is a
rectangular crop from Stage 1's bounding box. Cutout is deferred until the
backend is validated; do not conflate "no cutout" with "no crop" — the crop
is core to v1.

---

## High-Level Flow

```text
                         ┌──────────────────┐
                         │   Image Upload   │
                         └────────┬─────────┘
                                  ▼
                     ┌────────────────────────┐
                     │  STAGE 1: PREPROCESSING │
                     │  (Qwen)                 │
                     └────────────┬────────────┘
                                  │
                 ┌────────────────┼────────────────┐
                 ▼                ▼                 ▼
            processable   needs_user_input      rejected
                 │                │                 │
                 │                ▼                 ▼
                 │         Ask routing         Terminal —
                 │         question(s)         show reason,
                 │                │             stop pipeline
                 │                ▼
                 │         WAIT FOR USER
                 │                │
                 │                ▼
                 │      Re-run preprocessing
                 │      with accumulated answers
                 │      (loops back into the
                 │       3-way decision above,
                 │       up to a max attempt cap)
                 │
                 ▼
            Crop image (bbox + padding)
                 │
                 ▼
     ┌────────────────────────┐
     │  STAGE 2: ANALYSIS      │
     │  (clothing-analysis     │
     │   model)                │
     └────────────┬────────────┘
                  │
     ┌────────────┼────────────┐
     ▼                         ▼
 attributes complete    needs_user_input
     │                         │
     │                         ▼
     │                  Ask fabric / occasion /
     │                  occluded-attribute
     │                  question(s)
     │                         │
     │                         ▼
     │                  WAIT FOR USER
     │                         │
     │                         ▼
     │              Re-run analysis with
     │              accumulated answers
     │              (loops, capped)
     │
     ▼
Save wardrobe item (COMPLETED)
```

---

# Stage 1: Preprocessing

**Model:** Qwen (vision LLM)
**Input:** original image, plus any previously accumulated user answers from
earlier preprocessing attempts on this same job.
**Output:** routing decision only — never final attributes.

### Responsibilities

Qwen must determine, in order:

1. **Garment presence** — is a wearable garment present at all? Raw fabric,
   yarn/thread, home textiles (tablecloths, bedsheets), and craft materials
   are not garments even if visually similar.
2. **Item count** — how many distinct garments are present, and is there a
   single clear primary item, or are multiple items co-equal (e.g. a
   matched pair, color variants shot together)?
3. **Presentation** — worn / flat_lay / folded / draped_not_worn / hanging.
4. **Image quality** — sharp/lit/framed enough to identify confidently.
   Quality failures are *not* resolvable by asking the user a question.
5. **Category identification** — with a confidence score.
6. **Type/subtype identification** — with its own, separate confidence
   score. This is where traditional/regional garment ambiguity lives
   (dhoti vs. lungi vs. mundu, kurta vs. dress, etc.).
7. **Bounding-box feasibility** — separate from identification confidence.
   A folded or heavily draped item can have a confident category/type
   guess while still having a low-confidence bounding box.

Qwen must **not** perform: background removal, pixel-level segmentation,
image reconstruction, garment redesign, or detailed final attribute
extraction (color, material, season, occasion — those belong to Stage 2).

### Confidence threshold

Category and type identification each need to clear **0.75** to be
considered resolved. This number is a starting point — tune it against real
uploads (the dhoti/kurta cases are a good calibration set), but it must be
an explicit, tunable constant, not implicit in the prompt.

### Decision: three possible statuses

**`processable`** — Garment presence confirmed, image quality sufficient, a
single primary item is identified (or was already selected via a prior
user answer), category and type confidence are both ≥ 0.75, and a bounding
box can be drawn with reasonable confidence.

```json
{
  "status": "processable",
  "reason": null,
  "items": [
    {
      "category": "Bottomwear",
      "type": "Dhoti",
      "identification_confidence": 0.94,
      "bbox_confidence": 0.91,
      "bounding_box": { "x_min": 0.28, "y_min": 0.13, "x_max": 0.74, "y_max": 0.82 },
      "description": "Traditional white dhoti with a gold border."
    }
  ],
  "questions": []
}
```

**`needs_user_input`** — Category or type confidence is below 0.75, OR item
count is ambiguous but a user selection would resolve it, OR bounding-box
feasibility is low while identification is otherwise solid. Generate 1–2
focused questions maximum. Never ask about color, material, season, or
occasion here — those belong to Stage 2.

```json
{
  "status": "needs_user_input",
  "reason": null,
  "items": [],
  "questions": [
    {
      "id": "garment_type",
      "question": "What type of traditional garment is this?",
      "type": "single_choice",
      "options": ["Dhoti", "Lungi", "Mundu", "Other"]
    }
  ]
}
```

**`rejected`** — Garment presence check fails, OR image quality is
insufficient, OR item-count ambiguity has no question that would resolve
it. Terminal — no questionnaire is generated, because no user answer fixes
these problems.

```json
{
  "status": "rejected",
  "reason": "no_garment_detected",
  "items": [],
  "questions": []
}
```

Reason codes: `no_garment_detected`, `image_quality_insufficient`,
`unresolvable_ambiguity`.

### Multi-item images

The `items` array exists to eventually support multiple garments per image,
but v1 keeps routing simple: when multiple co-equal items are detected with
no clear primary, populate `items` with the detected candidates (category,
type, bbox guess for each) and set status to `needs_user_input` with a
question asking the user to pick one by index. Only the selected item
proceeds to cropping. True parallel multi-item processing is a future
extension, not v1 scope.

### Iterative questioning

Every re-run of preprocessing must include all previously accumulated
answers, not just the most recent one. The prompt explicitly instructs
Qwen to still re-verify quality/bbox feasibility even when a prior answer
resolves the specific question it was asked — a confirmed garment type
doesn't guarantee image quality or crop feasibility are fine.

Cap the number of preprocessing attempts per job (e.g. 3). On exceeding the
cap without reaching `processable`, transition to `rejected` with reason
`unresolvable_ambiguity` rather than looping indefinitely.

### Cropping

On `processable`, convert normalized bbox coordinates to pixel coordinates
using the image's actual width/height, add ~3–5% padding, and crop with
PIL/OpenCV. The original image is never overwritten — `original_image_url`
and `cropped_image_url` are stored as separate artifacts.

---

# Stage 2: Analysis

**Model:** existing clothing-analysis model.
**Input:** cropped image + semantic context from Stage 1 (category, type,
description) + any accumulated Stage 2 user answers.
**Output:** full wardrobe item attributes (name, category, subtype, colors,
material, season, occasion, style, etc.).

Stage 2 has its own, separate `needs_user_input` loop from Stage 1. A job
record must track which stage a pending questionnaire belongs to (e.g. a
`stage: "preprocessing" | "analysis"` field alongside `status`), so the
resume logic knows whether to re-invoke Qwen or the analysis model when the
user answers.

### When Stage 2 asks the user

The analysis model should only fall back to a user question when it
genuinely cannot extract an attribute from the image — not as a default
behavior. Three trigger conditions, each with a distinct reason code:

**1. Low visual confidence on a non-trivially-inferable attribute
(`reason: low_confidence`)**
Some attributes aren't reliably readable from a photo even when the
garment is fully visible — fabric composition is the main case (cotton vs.
poly-cotton or silk vs. synthetic satin can look near-identical). Ask only
when confidence is low; if the model can identify it, don't ask.

**2. Genuine ambiguity, not a confidence problem
(`reason: ambiguous_context`)**
Occasion is the main case here — the same plain garment can be casual or
festive depending on context the image doesn't carry. This should be asked
*sparingly*, only when the specific item scores as genuinely dual-purpose
against the occasion taxonomy — not as a blanket question on every upload.

**3. The attribute's region is occluded or out of frame
(`reason: attribute_occluded`)**
Different from the above two: the model isn't uncertain how to interpret
what it sees — the relevant pixels simply aren't in the image. Example:
sleeve length on a folded shirt where the sleeves are tucked under the
fold. Other cases: collar style hidden by draping, closure type hidden by
an overlapping layer, back design never photographed, garment length
cut off at the frame edge.

Before concluding an attribute is occluded, the model should distinguish
"I can see this area but I'm not confident" (→ don't ask, give best guess
or lower confidence) from "this area is not visible in the image at all"
(→ ask, since no amount of re-analysis recovers pixels that don't exist).

Only ask about occluded attributes that materially affect the schema
(e.g. sleeve length on Topwear) — not minor details (e.g. exact button
count). Do not request a new photo/angle from the user to resolve
occlusion in v1; that's a larger feature (multi-image association per
item) deferred to a future extension. For now, occluded attributes are
either answered directly by the user or left null/unknown.

### Example: needs_user_input (analysis)

```json
{
  "status": "needs_user_input",
  "stage": "analysis",
  "questions": [
    {
      "id": "sleeve_length",
      "question": "What is the sleeve length of this shirt?",
      "type": "single_choice",
      "options": ["Full sleeve", "Half sleeve", "Sleeveless"],
      "reason": "attribute_occluded"
    }
  ]
}
```

Cap analysis-stage attempts the same way as preprocessing (e.g. 3), after
which unresolved attributes are saved as `null`/`unknown` rather than
blocking the job indefinitely.

---

# Job State Machine

```text
UPLOADED
   ↓
PREPROCESSING
   ↓
   ├── NEEDS_USER_INPUT (stage: preprocessing)
   │        ↓
   │   WAITING_FOR_USER
   │        ↓
   │   PREPROCESSING   ← loop, capped
   │
   ├── REJECTED (terminal — show reason to user)
   │
   └── READY_FOR_CROPPING
            ↓
        CROPPING
            ↓
        ANALYZING
            ↓
            ├── NEEDS_USER_INPUT (stage: analysis)
            │        ↓
            │   WAITING_FOR_USER
            │        ↓
            │   ANALYZING   ← loop, capped
            │
            └── COMPLETED
```

Failure paths (distinct from `REJECTED`, which is a clean terminal
decision): `PREPROCESSING → FAILED` or `ANALYZING → FAILED` for actual
errors (model call failure, timeout, etc.), separate from the model
successfully deciding an image can't be processed.

`WAITING_FOR_USER` is a single shared status; the frontend and requeue
logic branch on the accompanying `stage` field to know which questionnaire
is pending and which model to re-invoke on answer submission.

---

# Job Data Shape

```json
{
  "status": "preprocessing",
  "stage": "preprocessing",
  "image_url": "...",
  "original_image_url": "...",
  "cropped_image_url": null,
  "preprocessing_attempts": 0,
  "analysis_attempts": 0,
  "preprocessing_result": { "items": [] },
  "analysis_result": {},
  "questions": [],
  "answers": [],
  "error": []
}
```

`answers` persists across attempts within a stage — every re-run must
receive the full accumulated set, not just the latest one.

---

# Design Rules (carried over and extended)

- **Original image is immutable.** `original_image_url` and
  `cropped_image_url` are always separate artifacts.
- **Do not trust low-confidence guesses.** Below-threshold confidence
  routes to a question or a rejection, never a silent best-effort guess
  into the final schema.
- **Do not over-question.** Each stage asks only what materially changes
  its own output — preprocessing asks about routing/cropping, analysis
  asks about attributes it cannot otherwise determine. Neither stage asks
  the other stage's questions.
- **User answers are context, not replacement data.** The original (or
  cropped) image remains available to the model on every re-run; answers
  supplement it, they don't substitute for re-checking the image.
- **No segmentation dependency in v1.** No `rembg`, no pixel masks, no
  transparent PNG generation. The only image manipulation is the
  Stage 1 crop.
- **Attempt caps prevent infinite loops.** Both stages cap re-runs; on
  exceeding the cap, preprocessing rejects the job and analysis saves with
  unresolved fields as `null`.

---

# Future Extensions (explicitly out of v1 scope)

- True parallel multi-item processing (multiple bounding boxes analyzed
  independently in one job, rather than asking the user to pick one).
- Requesting an additional photo/angle from the user to resolve occlusion,
  instead of asking a direct question or leaving the attribute unknown.
- Cutout/background removal for wardrobe grid display — decoupled from
  this analysis pipeline, evaluated separately once backend routing is
  validated.
- Per-category preprocessing rules (different question strategies for,
  e.g., footwear vs. drapewear).
- Automatic retry with a second vision model if Qwen is persistently
  uncertain.
- Manual bounding-box correction by the user.
