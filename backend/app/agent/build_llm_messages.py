from app.models.chat.message import Message


def build_llm_messages(
    history: list[Message],
    system_prompt: str,
) -> list[dict]:

    messages = [
        {
            "role": "system",
            "content": system_prompt,
        }
    ]

    for message in history:

        if message.role == "user":

            messages.append({
                "role": "user",
                "content": message.content or "",
            })

        elif message.role == "assistant":

            messages.append({
                "role": "assistant",
                "content": message.content or "",
            })

            # Later we'll reconstruct tool calls here

    return messages