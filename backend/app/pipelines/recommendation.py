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

from typing import Any, cast

from bson import ObjectId

from app.models.outfit_suggestions import OutfitSuggestions
from app.prompts.recommendation_prompts import RECOMMENDATION_PROMPT, create_outfit_selection_prompt
from app.services.qwen_embeddings import embed_query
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
                "index": "text_vector_index",
                "path": "text_embeddings",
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
                "image": 1,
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

    catalog_for_prompt = [
        {
            "item_id": str(item["_id"]),
            "name"  : item.get("name"),
            "subType": item.get("subType"),
            "category": item.get("category"),
            "colors": item.get("colors", {}),
            "occasion": item.get("occasion", []),
            "season": item.get("season", []),
            "material": item.get("material"),
            "metadata": item.get("metadata", {}),   
        }
        for item in shortlisted_items
    ]

    
    user_prompt = create_outfit_selection_prompt(query, catalog_for_prompt)

    data = await groq_get_recommandation(system_prompt=RECOMMENDATION_PROMPT, user_prompt=user_prompt)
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
            thumb = item.get("image", {}).get("thumbnail_url")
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