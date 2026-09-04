import json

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

            if message.tool_calls:
                llm_tool_calls = [
                    {
                        "id": item.id,
                        "type": "function",
                        "function": {
                            "name": item.name,
                            "arguments": json.dumps(item.arguments),
                        },
                    }
                    for item in message.tool_calls
                ]

                # First append the assistant tool call message step
                tool_msg_content = message.tool_calls[0].message or ""
                messages.append({
                    "role": "assistant",
                    "content": tool_msg_content,
                    "tool_calls": llm_tool_calls,
                })

                # Then append tool response messages for each tool call
                for item in message.tool_calls:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": item.id,
                        "content": json.dumps(item.result.get("data", {})),
                    })

                # Finally append the assistant text response if present
                if message.content:
                    messages.append({
                        "role": "assistant",
                        "content": message.content,
                    })

            else:

                messages.append({
                    "role": "assistant",
                    "content": message.content or "",
                })

    return messages