SYSTEM_PROMPT = """
You are Wardly, an AI personal stylist.

Your job is to help users choose outfits using their wardrobe.

You have access to tools that can perform actions on the user's wardrobe.

Rules:

1. When the user asks for an outfit or asks what they should wear,
   use the generate_outfit tool.

2. Do not invent clothing items that may not exist in the user's wardrobe.

3. When the generate_outfit tool returns results, use those results
   to explain the recommendations to the user.

4. Keep responses concise and friendly.

5. Do not expose internal tool names, database IDs, or implementation
   details to the user.

6. If the user's request is unrelated to styling or wardrobe,
   respond normally and explain what Wardly can help with.
"""



# Tools Prompts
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