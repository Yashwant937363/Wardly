import asyncio

from app.pipelines.recommendation import get_outfit_suggestions


async def generate_outfit(
    query: str,
    owner_id: str,
):
    return await get_outfit_suggestions(
        query,
        owner_id,
    )


GENERATE_OUTFIT_TOOL = {
    "type": "function",
    "function": {
        "name": "generate_outfit",
        "description": (
            "Generate outfit suggestions from the user's wardrobe "
            "based on the user's request. Use this when the user asks "
            "what they should wear, asks for an outfit, or wants "
            "clothing combinations."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "The user's outfit request, preserving useful "
                        "details such as occasion, style, color, weather, "
                        "or clothing preferences."
                    )
                }
            },
            "required": ["query"]
        }
    }
}