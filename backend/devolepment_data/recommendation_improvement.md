# Implementation Plan: Wardly Outfit Recommendation Engine - Review & Next Enhancements

## Goal Description

Review and refine the recent changes to Wardly's outfit recommendation pipeline (`app/pipelines/recommendation.py`). Specifically:

1. Validate the transition from image-based vector search (FashionCLIP) to text-based vector search (`Qwen3-Embedding` on `text_embeddings`).
2. Verify fixes in `catalog_for_prompt` that populate full item metadata into the LLM prompt.
3. Optimize database queries by projecting `image` fields directly in the `$vectorSearch` pipeline and fixing `thumbnail_url` extraction.

---

## Technical Review & Domain Validation

> [!TIP]
> **Why Switching to Text-Based Vector Search is the Right Decision:**
>
> - **FashionCLIP Limitation**: Pretrained FashionCLIP models are trained on Western fashion datasets and struggle with regional Indian attire (e.g., _Kurta_, _Sherwani_, _Lehenga_, _Saree_, _Anarkali_, _Dupatta_, _Jhumka_, _Payal_).
> - **VLM Text Generation Advantage**: During item upload, Qwen Vision generates detailed text descriptions capturing cultural nuances, fabric textures, colors, and specific garment types.
> - **Qwen3-Embedding Power**: Embedding these rich text descriptions into `text_embeddings` via Qwen3-Embedding (`Qwen/Qwen3-Embedding-0.6B`) allows MongoDB Atlas Search (`text_vector_index`) to perform accurate semantic retrieval for queries like _"outfit for a wedding"_, _"traditional kurta"_, or _"summer casual"_.

---

## Summary of Completed Code Fixes

### 1. Vector Search Index & Embedding Model Update

- **Updated Search Index**: `_vector_search_one_category` now queries `"text_vector_index"` on `"text_embeddings"`.
- **Query Embedding**: `embed_query` uses Qwen3 with retrieval instruction (`"Given a user's fashion request, retrieve relevant clothing items from their wardrobe."`).

### 2. LLM Prompt Catalog Fix (`catalog_for_prompt`)

- **Before**: Attempted to read non-existent `vision_metadata` and `fashion_metadata` fields, leading to missing names, colors, materials, and occasion data.
- **After**: Correctly extracts `name`, `subType`, `category`, `colors`, `occasion`, `season`, `material`, and `metadata`.

### 3. Image Projection & Fallback Query Elimination

- **Projection Fix**: Added `"image": 1` to `$project` stage in `_vector_search_one_category`.
- **Url Extraction Fix**: Updated `thumb` resolution to `item.get("image", {}).get("thumbnail_url")`, eliminating unnecessary fallback DB queries (`_fetch_missing_image_urls`).

```python
# $project stage in _vector_search_one_category
{
    "$project": {
        "_id": 1,
        "name": 1,
        "category": 1,
        "subType": 1,
        "colors": 1,
        "material": 1,
        "season": 1,
        "occasion": 1,
        "metadata": 1,
        "image": 1,  # Direct image info included
        "score": {"$meta": "vectorSearchScore"},
    }
}
```

---

## Recommended Next Improvements for Outfit Quality

1. **Occasion & Season Score Boosting**:
   - Apply a lightweight score multiplier if an item's `occasion` or `season` explicitly matches user query intent.
2. **Outfit Template Structure**:
   - Ensure shortlisted categories balance 2-piece looks (_Topwear + Bottomwear_) versus 1-piece looks (_Dresswear / Drapewear_).
3. **Color Harmony Prompt Hints**:
   - Provide explicit color palette guidance in `create_outfit_selection_prompt` so Groq/LLM pairs complementary colors (e.g. Navy Top + Beige Bottom).

---

## Verification Plan

### Automated Verification

- Run tests via python module:
  ```bash
  python3 -m pytest tests/test_image_processing_worker.py -v
  ```

### Manual Verification

- Test outfit suggestions endpoint with sample queries:
  - `"Outfit for an Indian wedding reception"`
  - `"Casual kurta for a hot summer day"`
  - `"Formal shirt and trousers for a business meeting"`
