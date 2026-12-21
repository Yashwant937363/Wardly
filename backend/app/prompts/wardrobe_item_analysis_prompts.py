"""
Two-stage clothing analysis prompts.

Stage 1 (BASE_ANALYSIS_PROMPT): run on every image, regardless of category.
Produces exactly the fields on `WardrobeItemBase`: category, subType, colors,
material, season, occasion, and the *shared* confidence keys (overall,
category, color, fabric). Fit/pattern confidence are scored in Stage 2,
since they only make sense once the metadata shape is known.

Stage 2 (CATEGORY_METADATA_PROMPTS[category]): run only after Stage 1 has
told you the `category`. Each prompt asks for exactly the fields on that
category's `*Metadata` Pydantic class — nothing more, nothing less — plus
confidence scores for those specific fields (merged into ConfidenceScores'
extra="allow" bucket, e.g. {"heelHeight": 0.88}).

Two categories (Innerwear, Headwear) have empty metadata classes in the
schema, so there is no Stage-2 prompt for them — Stage 1 alone is enough.

DESIGN NOTE — no closed enums:
Every field below is documented, not enumerated. Each description explains
what the field means and gives a few illustrative examples ("e.g. ..."),
but the model is free to write whatever value actually matches the image —
including something not listed — rather than being forced into the closest
wrong bucket from a fixed list. The trade-off is enforced with instructions
instead of a hard whitelist: keep values short, concrete, and drawn only
from what's visibly true of the item, not invented or generic filler.

Usage:

    base_result = call_llm(BASE_ANALYSIS_PROMPT, image)
    category = base_result["category"]  # e.g. "Footwear"
    if category in CATEGORY_METADATA_PROMPTS:
        meta_result = call_llm(CATEGORY_METADATA_PROMPTS[category], image,
                                context={"category": category, "subType": base_result["subType"]})
    else:
        meta_result = {}
"""

# ==========================================================================
# STAGE 1 — COMMON / BASE PROMPT (all categories)
# ==========================================================================

from app.models.wardrobe_schema import Category


BASE_ANALYSIS_PROMPT:str = """You are an expert fashion and computer vision assistant.

Analyze the clothing/accessory image and return ONLY a valid JSON object matching the schema below. No markdown, no ```json``` fences, no explanations — JSON only.

# SCHEMA

{
  "name":"<string>",
  "subType": "<string|null>",
  "colors": {
    "dominant": [
      {"name": "<string>", "rgb": [R,G,B], "percentage": <int>}
    ],
    "primary_color_family": "<string>",
    "secondary_color_family": "<string|null>"
  },
  "material": "<string>",
  "season": ["<string>", "..."],
  "occasion": ["<string>", "..."],
  "confidence": {
    "overall": <float 0-1>,
    "category": <float 0-1>,
    "color": <float 0-1>,
    "fabric": <float 0-1>
  }
}

# FIELD GUIDANCE

Every field is free text — write exactly what you see, in your own words. The notes below explain the intent of each field and give a few illustrative examples; they are not a closed list, so if the item doesn't match any example, describe it accurately instead of forcing it into one.

- name: a short, descriptive, human-readable label for this specific item, the way it would appear as a title in a wardrobe app — typically color + distinguishing detail + subType, e.g. "Navy Blue Checked Trousers", "Black Slim-Fit Dress Shirt", "Rust Orange Embroidered Kurti", "Silver-Tone Leather Strap Watch". Keep it to 3-6 words. Do not just repeat subType alone — name should be specific enough to tell this item apart from a similar one of the same subType.
- subType: the specific type of item within that category, e.g. "T-Shirt", "Polo Shirt", "Blouse", "Kurti" for Topwear; "Jeans", "Trousers", "Salwar" for Bottomwear; "Saree", "Lehenga", "Dupatta" for Drapewear; "Jacket", "Blazer", "Sherwani" for Outerwear; "Sneakers", "Loafers", "Sandals" for Footwear; "Belt" for Waistwear; "Necklace", "Scarf", "Tie" for Neckwear; and so on. Name the item the way a shopper would, in 1-3 words. Use null only if you genuinely can't tell what the item is.
- colors.dominant: one entry per visually significant color patch on the item. "name" should be a natural color name a person would use (e.g. "Navy Blue", "Rust Orange", "Off-white"), not a hex code. "percentage" is your best estimate of how much of the visible item that color covers; percentages across the list should sum to roughly 100.
- colors.primary_color_family: the single broad color family the item would be filed under in a closet (e.g. "Blue", "Black", "Multicolor", "Neutral").
- colors.secondary_color_family: a second broad color family if the item is genuinely two-toned or multi-colored; otherwise null.
- material: the fabric or material the item is made from, as you'd describe it in a product listing (e.g. "Cotton", "Denim", "Sterling Silver", "Faux Leather"). If you can't tell from the image, write "Unknown".
- season: which season(s) this item would realistically be worn in, as a short list (e.g. ["Winter"], ["Summer", "Monsoon"], ["All-Season"]). Base this on the material weight and cut, not guesswork about the photo's setting.
- occasion: which occasion(s) this item suits, as a short list (e.g. ["Casual"], ["Formal", "Work"], ["Party"], ["Ethnic", "Festive"]). Only list occasions you can actually justify from the item's style — don't pad the list.
- confidence.overall / category / color / fabric: your genuine certainty for each judgment, as a float between 0 and 1. Lower the score honestly when the image is ambiguous, cropped, poorly lit, or the item is partially obscured — don't default to a high number.

# RULES

1. Every value must be something you can justify from what's actually visible in the image — never invent details, and never fall back to a generic placeholder just to fill the field.
2. If a field genuinely can't be determined, use null rather than guessing.
3. Detect only the single main item in the image.
4. `season` and `occasion` are arrays — an item can belong to more than one, but don't over-list.
5. Confidence scores are floats between 0 and 1.
6. Output must be valid, parseable JSON — no trailing commas, no comments.

Return ONLY the JSON object."""


# ==========================================================================
# STAGE 2 — CATEGORY-SPECIFIC METADATA PROMPTS
# ==========================================================================
# Each prompt below mirrors one *Metadata Pydantic class field-for-field.
# The {category} / {subtype} placeholders should be filled with Stage 1's
# output before sending, so the model isn't re-guessing what it already
# determined.

_PROMPT_HEADER = """You are an expert fashion and computer vision assistant.

This image has already been classified as category="{category}".
Analyze ONLY the attributes below for this specific item and return ONLY a valid JSON object matching the schema. No markdown, no ```json``` fences, no explanations — JSON only.

# SCHEMA
{schema}

# FIELD GUIDANCE
{guidance}

# RULES
1. Every value is free text — describe what you actually see; don't force it into an example below if it doesn't fit, and don't invent detail you can't justify from the image.
2. If a field genuinely can't be determined, use null.
3. Confidence scores are floats between 0 and 1 — lower them honestly for ambiguous or partially-visible attributes.
4. Output must be valid, parseable JSON — no trailing commas, no comments.

Return ONLY the JSON object."""


def _build(schema_lines: str, guidance_lines: str) -> str:
    return _PROMPT_HEADER.replace("{schema}", schema_lines).replace("{guidance}", guidance_lines)


CATEGORY_METADATA_PARTS: dict[Category, tuple[str, str]] = {
    Category.TOPWEAR: (
        '''"sleeveType": "<string>",
  "neckline": "<string>",
  "fit": "<string>",
  "pattern": "<string>",
  "length": "<string>"''',
        '''- sleeveType: how the sleeves are cut, e.g. "Full", "Half", "Sleeveless", "3-quarter", "Cap Sleeve". Describe what's visible, not a guess.
- neckline: the collar/neckline shape, e.g. "Round", "V-neck", "Collar", "Boat neck", "Halter Neck", "Turtleneck", "Mandarin Collar".
- fit: how the garment sits on the body, e.g. "Slim", "Loose", "Regular", "Oversized".
- pattern: the surface design, e.g. "Solid", "Striped", "Printed", "Checked", "Floral", "Graphic", "Polka Dot".
- length: how far down the torso it extends, e.g. "Regular", "Crop", "Longline".'''
    ),
    Category.BOTTOMWEAR: (
        '''"fit": "<string>",
  "length": "<string>",
  "waistRise": "<string>",
  "closure": ["<string>", "..."]''',
        '''- fit: the leg silhouette, e.g. "Skinny", "Straight", "Wide", "Bootcut", "Tapered", "Flared".
- length: how much leg it covers, e.g. "Full", "Capri", "Shorts", "Cropped".
- waistRise: where the waistband sits, e.g. "High", "Mid", "Low".
- closure: list every visible fastening mechanism, e.g. "Drawstring", "Elastic", "Zipper", "Buttons", "Hook" — include all that apply; use an empty list if none is visible.'''
    ),
    Category.DRESSWEAR: (
        '''"length": "<string>",
  "neckline": "<string>",
  "sleeveType": "<string>",
  "fit": "<string>"''',
        '''- length: hemline relative to the body, e.g. "Midi", "Mini", "Maxi".
- neckline: the neckline shape, e.g. "Halter", "Round", "Off-shoulder", "Sweetheart", "V-neck", "One Shoulder".
- sleeveType: sleeve cut, e.g. "Sleeveless", "Full", "Half", "Cap Sleeve", "Three Quarter".
- fit: overall silhouette, e.g. "A-line", "Bodycon", "Flowy", "Wrap", "Fit and Flare", "Shift".'''
    ),
    Category.DRAPEWEAR: (
        '''"drapeType": "<string>",
  "blouseIncluded": <bool>,
  "workType": "<string>",
  "fabricWeight": "<string>"''',
        '''- drapeType: the specific draped garment style, e.g. "Saree", "Lehenga", "Half-saree".
- blouseIncluded: true only if a separate blouse/top is visibly part of the set in the image.
- workType: the embellishment or embroidery style, e.g. "Zari", "Plain", "Embroidered", "Printed", "Sequinned".
- fabricWeight: how heavy the drape looks, e.g. "Heavy" (structured, richly worked) or "Light" (flowy, sheer).'''
    ),
    Category.OUTERWEAR: (
        '''"closureType": "<string>",
  "warmthLevel": "<string>"''',
        '''- closureType: how the front fastens, e.g. "Zip", "Button", "Open" (no fastening, worn loose).
- warmthLevel: how insulating it looks based on material and thickness, e.g. "Light", "Medium", "Heavy".'''
    ),
    Category.INNERWEAR: ("",""),
    Category.FOOTWEAR: (
        '''"heelHeight": "<string>",
  "closureType": "<string>",
  "soleType": "<string>"''',
        '''- heelHeight: e.g. "Flat", "Low", "Medium", "High".
- closureType: how the shoe stays on the foot, e.g. "Laces", "Velcro", "Slip-on", "Buckle".
- soleType: the visible sole material, e.g. "Rubber", "Leather", "Foam".'''
    ),
    Category.HOSIERY: (
        '''"length": "<string>",
  "thickness": "<string>"''',
        '''- length: how far up the leg it goes, e.g. "Knee-high", "Ankle", "Thigh-high".
- thickness: fabric density, e.g. "Sheer", "Regular", "Thermal".'''
    ),
    Category.HEADWEAR: ("", ""),
    Category.EYEWEAR: (
        '''"frameShape": "<string>",
  "lensType": "<string>"''',
        '''- frameShape: the frame's silhouette, e.g. "Cat-eye", "Round", "Square", "Aviator", "Rectangle", "Oversized".
- lensType: what the lenses appear to be for, e.g. "Sunglasses" (visibly tinted/dark), "Prescription" (clear), "Blue-light".'''
    ),
    Category.EARWEAR: (
        '''"closure": "<string>"''',
        '''- closure: how the earring attaches, e.g. "Push-back", "Screw-back", "Hook", "Clip-on".'''
    ),
    Category.NECKWEAR: (
        '''"length": "<string>"''',
        '''- length: how the piece sits relative to the neck/chest, e.g. "Choker" (tight to the neck), "Medium", "Long" (falls below the collarbone).'''
    ),
    Category.WRISTWEAR: (
        '''"strapMaterial": "<string|null>"''',
        '''- strapMaterial: what the band/strap is made of, e.g. "Leather", "Metal", "Fabric". Use null if the item has no strap at all (e.g. a solid bangle).'''
    ),
    Category.ANKLEWEAR: (
        '''"hasBells": <bool>''',
        '''- hasBells: true only if small bells/ghungroo are visibly attached to the anklet.'''
    ),
    Category.BAGS: (
        '''"strapType": "<string>",
  "compartments": "<string>"''',
        '''- strapType: how it's meant to be carried, e.g. "Crossbody" (long strap worn diagonally), "Handheld" (no long strap), "Shoulder" (single shoulder-length strap).
- compartments: whether multiple distinct visible sections/pockets exist, e.g. "Multiple", "Single".'''
    ),
    Category.WAISTWEAR: (
        '''"buckleType": "<string>",
  "adjustable": <bool>''',
        '''- buckleType: the fastening mechanism, e.g. "Pin", "Magnetic", "Hook".
- adjustable: true if the item visibly has multiple holes/notches or another way to change its size.'''
    ),
}


_COMBINED_PROMPT_TEMPLATE = """You are an expert fashion and computer vision assistant.

Analyze the clothing/accessory image, already classified as category="{category}". Return ONLY a valid JSON object matching the schema below. No markdown, no ```json``` fences, no explanations — JSON only.

You are NOT responsible for re-determining category or subtype routing — that
was already decided upstream. Focus only on the detailed attributes below.

# DECIDING STATUS

Before writing the result, check each field against these three conditions,
in order. Only ask a question when one of them genuinely applies — most
images should resolve with status "proceed" and no questions at all.

1. LOW VISUAL CONFIDENCE (material only)
   Some materials look nearly identical in a photo (cotton vs. poly-cotton,
   silk vs. synthetic satin). If you cannot confidently tell the material
   from the image, do not guess — ask the user instead of writing "Unknown"
   silently.

2. GENUINE AMBIGUITY (occasion only)
   Ask about occasion only when the specific item is genuinely dual-purpose
   in a way that materially changes its occasion tags (e.g. a plain solid
   kurta that could be casual or festive). Do NOT ask this for every item —
   only when the occasion call is truly unclear from style alone.

3. ATTRIBUTE OCCLUDED (any visual attribute a field or the metadata block
   asks for — e.g. sleeve length, collar type, closure type, back design)
   Ask only when the relevant part of the garment is not visible in this
   image at all (cropped out of frame, folded under, hidden by another
   layer) — not when it's visible but you're simply unsure how to classify
   it. If you can see the region but aren't sure, make your best call and
   note lower confidence internally; don't ask.

Ask at most 1-2 questions total, only for fields where one of the three
conditions above genuinely applies. Never ask about anything you can
already determine from the image — color, obvious pattern, and anything
clearly visible should just be answered directly in "result", not asked
about.

If no question is needed: status = "proceed", "questions" = [], and
"result" is fully populated.

If one or more fields need a question: status = "needs_user_input",
"questions" contains those questions, and "result" is null — do not
partially fill result with your best guesses for the uncertain fields;
wait for the answer.

If the image is too unclear to analyze any attribute reliably (this should
be rare, since preprocessing already confirmed a processable garment):
status = "failed", with a "reason" explaining why, "questions" = [], and
"result" = null.

# PREVIOUSLY ANSWERED QUESTIONS

If you are given previously answered questions for this image, treat those
answers as ground truth for that specific field — do not re-ask about it
and do not second-guess it against the image. Still evaluate every other
field independently.

# RESULT SCHEMA (only when status is "proceed")

"result": {{
  "name": "<string>",
  "subType": "<string|null>",
  "colors": {{
    "dominant": [
      {{"name": "<string>", "rgb": [R,G,B], "percentage": <int>}}
    ],
    "primary_color_family": "<string>",
    "secondary_color_family": "<string|null>"
  }},
  "material": "<string>",
  "season": ["<string>", "..."],
  "occasion": ["<string>", "..."],
  "description": "<string>",
  "metadata": {metadata_schema_block}
}}

# FIELD GUIDANCE

Every field is free text — write exactly what you see. Not a closed list — describe accurately if an item doesn't match an example.

- name: a short, descriptive, human-readable label — typically color + distinguishing detail + subType, e.g. "Navy Blue Checked Trousers", "Silver-Tone Leather Strap Watch". Keep it to 3-6 words. Don't just repeat subType alone.
- subType: the specific type of item within the category, in 1-3 words, the way a shopper would name it. Use null only if you genuinely can't tell what the item is.
- colors.dominant: one entry per visually significant color patch. "name" is a natural color name (e.g. "Navy Blue", "Rust Orange"), not a hex code. "percentage" is your best estimate; the list should sum to roughly 100.
- colors.primary_color_family: the single broad color family (e.g. "Blue", "Black", "Multicolor", "Neutral").
- colors.secondary_color_family: a second family if genuinely two-toned/multi-colored; otherwise null.
- material: the fabric/material as you'd describe it in a product listing. Use "Unknown" only after confirming it doesn't meet the LOW VISUAL CONFIDENCE bar above for asking instead.
- season: which season(s) this item suits, as a short list, based on material weight and cut — not guesswork about the photo's setting.
- occasion: which occasion(s) this item suits, as a short list — only what you can justify from its style.
{metadata_guidance_block}

# DESCRIPTION FIELD (FOR SEMANTIC SEARCH)

The "description" field is embedded and used to match this item against
natural-language user requests (e.g. "something light and breathable for
a summer wedding", "casual everyday top"). Write it accordingly, not as a
generic caption:

- 2-4 sentences, natural flowing prose — not a keyword list, but written
  so it naturally contains the terms a user would actually search with.
- Explicitly mention: garment type/subType, primary color(s), material,
  fit/silhouette if visible, and at least one occasion and one season —
  synthesized into sentences, not just restating the other fields
  side-by-side.
- Include style descriptors a shopper would use: e.g. "relaxed fit",
  "tailored", "breathable", "lightweight", "formal", "everyday", "festive",
  "layering piece" — whichever genuinely apply, based on what's visible.
- Self-contained: someone reading only this description, with no other
  fields, should understand what the item looks like and when they'd wear
  it.
- Do not editorialize with opinions ("a must-have", "stylish choice") —
  stay descriptive, not promotional; embeddings match on concrete
  attributes, not marketing language.
- If status is "needs_user_input", do not write a description — it depends
  on fields not yet resolved. Generate it only once status is "proceed".

# RULES

1. Every value must be justified by what's actually visible in the image — never invent details or fall back to a generic placeholder.
2. Detect only the single main item in the image.
3. `season` and `occasion` are arrays — an item can belong to more than one, but don't over-list.
4. Output must be valid, parseable JSON — no trailing commas, no comments.
5. Do not ask about color, pattern, or anything clearly visible. Only the
   three conditions above justify a question.

# OUTPUT FORMAT

Return ONLY this JSON object — no markdown, no explanation, exactly one object:

{{
  "status": "proceed" | "needs_user_input" | "failed",
  "reason": "short explanation or null",
  "questions": [
    {{"id": "material", "question": "...", "type": "single_choice", "options": ["..."], "answer": null}}
  ],
  "result": <RESULT SCHEMA above, or null>
}}

questions must be [] unless status is "needs_user_input".
result must be null unless status is "proceed".
Do not add any fields beyond what's defined above."""


def get_combined_prompt(category: Category) -> str:
    parts = CATEGORY_METADATA_PARTS.get(category)

    if parts is None:
        metadata_schema_block = "{}"
        metadata_guidance_block = ""
    else:
        schema_lines, guidance_lines = parts
        metadata_schema_block = "{\n    " + schema_lines.replace("\n", "\n    ") + "\n  }"
        metadata_guidance_block = "\n" + guidance_lines

    return _COMBINED_PROMPT_TEMPLATE.format(
        category=category.value,
        metadata_schema_block=metadata_schema_block,
        metadata_guidance_block=metadata_guidance_block,
    )


if __name__ == "__main__":
    print(BASE_ANALYSIS_PROMPT[:200], "...\n")
    # print(get_metadata_prompt(Category.FOOTWEAR))