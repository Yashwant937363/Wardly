"""
AI outfit-suggestion agent.

Flow:
    query text (e.g. "I want to go to a party")
        -> embed query text with FashionCLIP's TEXT encoder — same 512-dim
           space as the image embeddings already stored on each item, so
           text and image vectors are directly comparable
        -> MongoDB Atlas $vectorSearch, filtered to this owner's closet
           -> shortlist of candidate items
        -> Gemini (structured output) turns the shortlist into 1-2 outfit
           combinations, referencing only items that are actually in the
           shortlist

Requires the "wardrobe_vector_index" MongoDB Atlas Search index (vector
field on vision_metadata.embedding, numDimensions=512, similarity=cosine,
plus a filter field on owner_id) described earlier in this build.
"""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from typing import Any, cast

from bson import ObjectId
from pydantic import BaseModel

from app.models.outfit_suggestions import OutfitSuggestions
from app.services.fashion_clip import embed_query
import asyncio
from app.models.wardrobe_schema import WardrobeItemDocument
from app.services.groq_client import get_recommandations as groq_get_recommandation

async def _get_owned_categories(owner_id: str) -> list[str]:
    """
    Which categories does this owner actually have items in? No hardcoded
    category list — just asks Mongo what's really there, so the shortlist
    adapts to whatever this specific closet contains.
    """
    return await WardrobeItemDocument.get_pymongo_collection().distinct("category", {"owner_id": owner_id})

async def _vector_search_one_category(
    query_embedding: list[float], owner_id: str, category: str, per_category_limit: int
) -> list[dict]:
    """
    One $vectorSearch call scoped to a single category.
    """
    pipeline = [
        {
            "$vectorSearch": {
                "index": "wardrobe_vector_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": max(per_category_limit * 10, 100),
                "limit": per_category_limit,
                "filter": {"owner_id": owner_id, "category": category},
            }
        },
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
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]
    collection = WardrobeItemDocument.get_pymongo_collection()
    # Beanie's type hints incorrectly infer `aggregate()` as returning a coroutine,
    # while at runtime it returns an AsyncCommandCursor. Cast to Any to prevent
    # Pylance from incorrectly flagging the valid `.to_list()` call below.
    cursor = cast(Any, collection.aggregate(pipeline))

    results = await cursor.to_list(length=None)

    return results

async def shortlist_items(
    query_embedding: list[float], owner_id: str, per_category_limit: int = 3
) -> list[dict]:
    """
    Category-diverse shortlist: one vector search per category the owner
    actually has items in, run concurrently, then merged.
    """
    categories = await _get_owned_categories(owner_id)
    if not categories:
        return []

    print("Categories", categories)
    results_per_category = await asyncio.gather(*[
        _vector_search_one_category(query_embedding, owner_id, category, per_category_limit)
        for category in categories
    ])
 
    merged: list[dict] = []
    for category_results in results_per_category:
        merged.extend(category_results)
    return merged



async def build_outfit_suggestions(query: str, shortlisted_items: list[dict]) -> OutfitSuggestions:
    """
    Ask Gemini to build 1-2 outfit combinations from the shortlisted items.
    Gemini is instructed to reference only item_ids present in the
    shortlist; get_outfit_suggestions() double-checks this afterward
    since instruction-following alone isn't a hard guarantee.
    """
    from google import genai

    print("before calling gemini api")
    catalog_for_prompt = [
        {
            "item_id": str(item["_id"]),
            "category": item.get("category"),
            "colors": item.get("vision_metadata", {}).get("colors"),
            "detected_attributes": item.get("vision_metadata", {}).get("detected_attributes"),
            "fashion_metadata": item.get("fashion_metadata"),
        }
        for item in shortlisted_items
    ]

    system_prompt = """
You are an expert personal stylist.

Your task is to recommend 1-2 complete outfit combinations using ONLY the items
provided in the wardrobe shortlist.

Rules:

1. Use ONLY the provided wardrobe items.
   - Never invent new clothing, accessories, colors, or brands.
   - Never mention garments that are not present in the shortlist.

2. Every selected item MUST be referenced using its exact `item_id`.

3. Each outfit must contain at most one item from each category.
   (Example: one Topwear, one Bottomwear, one Footwear, one Wristwear, one Neckwear.)

4. Choose items that are compatible with:
   - the user's occasion
   - the requested style/theme
   - season (when applicable)
   - color harmony
   - formality level

5. Respect garment compatibility.
   - Neckties may ONLY be paired with collared shirts
     (Formal Shirt, Dress Shirt, Button-down Shirt).
   - Never pair a tie with T-Shirts, hoodies, sweatshirts, or other non-collared tops.
   - Formal shoes should generally accompany formal or smart-casual outfits.
   - Sneakers should only be used when appropriate for the requested occasion.

6. Never misrepresent an item.
   - A T-Shirt is not a Formal Shirt.
   - Sneakers are not Oxford shoes.
   - Track pants are not trousers.
   - Always rely on the item's category, subtype, metadata, and occasion.

7. If the user requests a mandatory item or theme
   (for example "wear a red tie"),
   every generated outfit MUST satisfy that requirement using an available wardrobe item.

8. If the wardrobe does not contain the ideal item,
   acknowledge the limitation and recommend the closest valid alternative.
   Never invent missing garments.

9. Keep explanations concise and specific to the selected items.
   Do not mention clothing that is not part of the outfit.

10. Before returning the answer, verify:
    - Every item exists in the shortlist.
    - Every item is compatible with the others.
    - The outfit satisfies the user's request.
    - No nonexistent items are mentioned.
"""
    user_prompt = f"""
    User request:
    "{query}"

    Below is the shortlisted wardrobe.

    Select the best possible outfit(s) that satisfy the request while following all compatibility rules.

    Wardrobe:
    {catalog_for_prompt}
    """

    data = await groq_get_recommandation(system_prompt=system_prompt, user_prompt=user_prompt)
    print("Got Output")
    return data

async def _fetch_missing_image_urls(item_ids: list[str]) -> dict[str, str]:
    """
    Fallback for items whose shortlist projection didn't carry a
    thumbnail_url (e.g. an older document written before that field
    existed). Only hit when a gap is actually detected, and only for
    the specific ids that need it.
    """
    if not item_ids:
        return {}

    cursor = WardrobeItemDocument.get_pymongo_collection().find(
        {"_id": {"$in": [ObjectId(i) for i in item_ids]}},
        {"image.thumbnail_url": 1},
    )
    docs = await cursor.to_list(length=None)
    return {
        str(doc["_id"]): doc.get("image", {}).get("thumbnail_url")
        for doc in docs
    }

_QUERY_ENRICHMENT_PROMPT = """
You are a fashion retrieval assistant.

Your task is to rewrite the user's outfit request into a generalized visual
description that maximizes retrieval quality for an image-embedding fashion search
model (FashionCLIP).

The goal is NOT to design the perfect outfit.
The goal is to describe the kinds of clothing that should be retrieved from
the wardrobe.

Guidelines:

1. Describe clothing using broad visual attributes instead of highly specific items.
   Prefer:
   - garment categories
   - colors
   - fit
   - style
   - material (only if implied)
   - formality level

2. Avoid unnecessary specificity.
   GOOD:
   - collared shirt
   - formal shirt
   - dark trousers
   - leather shoes
   - casual sneakers
   - neutral colors
   - smart casual outfit

   BAD:
   - light blue chambray button-down shirt
   - slim dark-wash selvedge jeans
   - brown leather strap watch with stainless steel bezel

3. Preserve every explicit user requirement.
   If the user specifies:
   - a color
   - a garment
   - a theme
   - a style
   then include it exactly.

   Example:
   "red tie"
   MUST remain
   "red tie"

4. Expand implicit requirements into general clothing concepts.

   Example:

   User:
   "Casual weekend brunch"

   Good description:
   "A casual smart outfit with a collared shirt or casual top, comfortable trousers or jeans, casual sneakers or loafers, and minimal accessories in relaxed neutral or light colors."

5. Include all garment categories that are likely to be relevant:
   - topwear
   - bottomwear
   - footwear
   - accessories only when implied or explicitly requested

6. Describe what should appear in images rather than explaining the occasion.

7. Prefer generalized fashion vocabulary that improves semantic retrieval:
   examples:
   casual
   smart casual
   business casual
   formal
   sporty
   relaxed fit
   slim fit
   straight fit
   neutral colors
   earth tones
   monochrome
   leather shoes
   sneakers
   loafers
   collared shirt
   formal shirt
   chinos
   trousers
   jeans
   blazer
   watch
   tie

8. Do NOT invent brands, fabrics, patterns, or colors unless implied by the query.

9. Produce one natural paragraph suitable for embedding search.

User request:
"{query}"

Return ONLY the JSON matching the required schema.
"""




    

# ----------------------------------------------------------------------
# Orchestrator
# ----------------------------------------------------------------------

async def get_outfit_suggestions(query: str, owner_id: str) -> OutfitSuggestions:
    print("Function Call")
    query_embedding = embed_query(query)
    print("Got Query Embeddings")
    shortlisted = await shortlist_items(query_embedding, owner_id)
    print(f"Got {len(shortlisted)} items:\n")
    for item in shortlisted:
        print(item)
    print("done shortlisted")

    if not shortlisted:
        raise ValueError("No wardrobe items found for this user yet.")

    suggestions = await build_outfit_suggestions(query, shortlisted)

    # Defensive check: make sure Gemini didn't reference an item_id that
    # wasn't actually in the shortlist (instruction-following isn't a
    # hard guarantee, especially across model/version changes).
    items_by_id = {str(item["_id"]): item for item in shortlisted}
    missing_image_ids: list[str] = []

    for combo in suggestions.combinations:
        for outfit_item in combo.items:
            item = items_by_id.get(outfit_item.item_id)
            if item is None:
                raise ValueError(
                    f"Gemini referenced item_id '{outfit_item.item_id}' "
                    "that wasn't in the shortlist — discarding this response."
                )
            thumb = item.get("vision_metadata", {}).get("image", {}).get("thumbnail_url")
            if thumb:
                outfit_item.image_url = thumb
            else:
                missing_image_ids.append(outfit_item.item_id)

    if missing_image_ids:
        fetched = await _fetch_missing_image_urls(missing_image_ids)
        for combo in suggestions.combinations:
            for outfit_item in combo.items:
                if outfit_item.image_url is None and outfit_item.item_id in fetched:
                    outfit_item.image_url = fetched[outfit_item.item_id]

    return suggestions


if __name__ == "__main__":
    query = "i want a outfit for wedding"
    owner_id = "user_123"

    fake_query_embedding = embed_query(query=query)  # or any real text you want to test
    results = shortlist_items(fake_query_embedding, owner_id="user_123")

    # print(f"Got {len(results)} items:\n")
    # for item in results:
    #     print(item)