import asyncio
import json
import os
from typing import Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from app.models.wardrobe_schema import WardrobeItemDocument
from app.services.groq_client import generate_item_description
from app.services.key_manager import init_on_startup
from app.config.mongo_client import close_db, init_db
from app.services.qwen_embeddings import generate_embedding


async def process_text_embeddings():
    """Iterate over all existing WardrobeItem documents and generate text embeddings if missing."""
    print("Initializing Database and API Keys...")
    await init_db()
    await init_on_startup()

    print("Fetching all wardrobe items...")
    items = await WardrobeItemDocument.find_all().to_list()
    print(f"Found total {len(items)} wardrobe item document(s).")

    processed_count = 0
    skipped_count = 0
    error_count = 0

    for item in items:
        # Check if text embeddings are already generated
        if item.text_embeddings and len(item.text_embeddings) > 0:
            print(
                f"[SKIP] Item '{item.name}' (ID: {item.id}) - text_embeddings already generated."
            )
            skipped_count += 1
            continue

        print(f"\n[PROCESSING] Item '{item.name}' (ID: {item.id})...")
        try:
            # 1. Generate text description using LLM
            description = await generate_item_description(item)
            print(f"  Generated Description: {description}")

            # 2. Generate embeddings using Qwen embeddings service
            text_emb = generate_embedding(description)
            print(f"  Generated Embedding Vector (dim={len(text_emb)})")

            # 3. Update document with text_embeddings (and maintain image_embeddings)
            item.text_embeddings = text_emb

            await item.save()
            print(
                f"  [SUCCESS] Updated text_embeddings in DB for '{item.name}'."
            )
            processed_count += 1

        except Exception as e:
            print(
                f"  [ERROR] Failed processing item '{item.name}' (ID: {item.id}): {e}"
            )
            error_count += 1

    print("\n==========================================")
    print("Execution Summary:")
    print(f"  Processed: {processed_count}")
    print(f"  Skipped  : {skipped_count}")
    print(f"  Errors   : {error_count}")
    print(f"  Total    : {len(items)}")
    print("==========================================")

    await close_db()


if __name__ == "__main__":
    asyncio.run(process_text_embeddings())
