import json
import traceback

from beanie import PydanticObjectId

from app.agent.build_llm_messages import build_llm_messages
from app.agent.prompts import GENERATE_OUTFIT_TOOL, SYSTEM_PROMPT
from app.agent.tools.outfit import generate_outfit

from app.models.agent import (
    AgentResponse,
    AgentToolResult,
    MessageResponse,
    ToolExecutionResponse,
)
from app.models.chat.message import Message, ToolExecution
from app.models.outfit_suggestions import OutfitSuggestions

from app.services.groq_client import _create_completion


TOOLS = [
    GENERATE_OUTFIT_TOOL,
]


async def run_agent(
    message: str,
    conversation_id: PydanticObjectId,
    owner_id: str,
) -> AgentResponse:
    try:
        owner_object_id = PydanticObjectId(owner_id)
        # --------------------------------------------------
        # 1. Save user message
        # --------------------------------------------------

        user_message = Message(
            conversation_id=conversation_id,
            owner_id=owner_object_id,
            role="user",
            content=message,
        )

        await user_message.insert()

        # --------------------------------------------------
        # 2. Load conversation history
        # --------------------------------------------------

        history = await Message.find(
            Message.owner_id == owner_object_id,
            Message.conversation_id == conversation_id,
        ).sort(
            "created_at"
        ).to_list()

        # --------------------------------------------------
        # 3. Convert DB messages → LLM messages
        # --------------------------------------------------

        messages = build_llm_messages(
            history,
            SYSTEM_PROMPT,
        )

        accumulated_tool_executions: list[ToolExecution] = []

        # --------------------------------------------------
        # 4. Agent loop
        # --------------------------------------------------

        while True:

            completion = await _create_completion(
                models=["openai/gpt-oss-120b","openai/gpt-oss-20b"],
                function_name="agent_chat",
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0.3,
                max_completion_tokens=2048,
                reasoning_effort="medium",
                stream=False,
            )

            response = completion.choices[0].message

            # --------------------------------------------------
            # 5. No tool → final response
            # --------------------------------------------------

            if not response.tool_calls:

                assistant_message = Message(
                    conversation_id=conversation_id,
                    owner_id=owner_object_id,
                    role="assistant",
                    content=response.content or "",
                    tool_calls=accumulated_tool_executions,
                )

                await assistant_message.insert()

                return AgentResponse(
                    conversation_id=conversation_id,
                    messages=[
                        MessageResponse(
                            id=str(user_message.id),
                            conversation_id=str(
                                user_message.conversation_id
                            ),
                            owner_id=str(user_message.owner_id),
                            role=user_message.role,
                            content=user_message.content,
                            tool_calls=[],
                            created_at=user_message.created_at,
                        ),
                        MessageResponse(
                            id=str(assistant_message.id),
                            conversation_id=str(
                                assistant_message.conversation_id
                            ),
                            owner_id=str(
                                assistant_message.owner_id
                            ),
                            role=assistant_message.role,
                            content=assistant_message.content,
                            tool_calls=[
                                ToolExecutionResponse(
                                    **t.model_dump()
                                )
                                for t in (
                                    assistant_message.tool_calls
                                )
                            ],
                            created_at=assistant_message.created_at,
                        ),
                    ],
                )

            # --------------------------------------------------
            # 6. LLM requested tools
            # --------------------------------------------------

            messages.append(response)

            for tool_call in response.tool_calls:

                arguments = json.loads(
                    tool_call.function.arguments
                )

                # --------------------------------------------------
                # 7. Execute generate_outfit
                # --------------------------------------------------

                if tool_call.function.name == "generate_outfit":

                    result = await generate_outfit(
                        query=arguments["query"],
                        owner_id=owner_id,
                    )

                    tool_result = AgentToolResult[
                        OutfitSuggestions
                    ](
                        tool="generate_outfit",
                        data=result,
                    )

                    accumulated_tool_executions.append(
                        ToolExecution(
                            id=tool_call.id,
                            name=tool_call.function.name,
                            arguments=arguments,
                            message=response.content or None,
                            result=tool_result.model_dump(),
                        )
                    )

                    # --------------------------------------------------
                    # 8. Send tool result back to LLM
                    # --------------------------------------------------

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result.model_dump_json(),
                    })

    except Exception as e:
        print(f"[agent] Error: {e}", flush=True)
        traceback.print_exc()
        raise