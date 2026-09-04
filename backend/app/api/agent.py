from beanie import PydanticObjectId
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException

from app.agent.agent import run_agent
from app.auth.dependencies import get_current_user
from app.models import user
from app.models.agent import MessageResponse, ToolExecutionResponse
from app.models.chat.conversation import Conversation
from app.models.chat.message import Message
from app.models.user import User


router = APIRouter(prefix="/agent", tags=["Agent"])


def generate_conversation_title(message: str) -> str:
    title = message.strip()

    if len(title) > 50:
        title = title[:50].rsplit(" ", 1)[0] + "..."

    return title

class AgentChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    

@router.post("/chat")
async def chat(payload: AgentChatRequest, user: User = Depends(get_current_user)):

    message = payload.message.strip()

    if user.id is None:
        raise HTTPException(
            status_code=500,
            detail="Authenticated user has no ID",
        )

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message can't be empty.",
        )

    if not payload.conversation_id:
        title = generate_conversation_title(message)
        conversation = Conversation(owner_id=user.id, title=title)
        await conversation.insert()
        payload.conversation_id = str(conversation.id)
    
    try:
        response = await run_agent(
            message=message,
            conversation_id=PydanticObjectId(payload.conversation_id),
            owner_id=str(user.id),
        )

        return response

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e),
        )

    except Exception as e:
        print(f"[agent] Error: {e}")

        raise HTTPException(
            status_code=503,
            detail="Wardly agent is temporarily unavailable.",
        )


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    user: User = Depends(get_current_user),
):
    if user.id is None:
        raise HTTPException(
            status_code=500,
            detail="Authenticated user has no ID",
        )

    try:
        conv_obj_id = PydanticObjectId(conversation_id)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID format.",
        )

    messages = (
        await Message.find(
            Message.owner_id == user.id,
            Message.conversation_id == conv_obj_id,
        )
        .sort("created_at")
        .to_list()
    )

    return [
        MessageResponse(
            id=str(m.id),
            conversation_id=str(m.conversation_id),
            owner_id=str(m.owner_id),
            role=m.role,
            content=m.content,
            tool_calls=[
                ToolExecutionResponse(**t.model_dump())
                for t in m.tool_calls
            ],
            created_at=m.created_at,
        )
        for m in messages
    ]


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    user: User = Depends(get_current_user),
) -> Conversation:
    if user.id is None:
        raise HTTPException(
            status_code=500,
            detail="Authenticated user has no ID",
        )

    conversations = (
        await Conversation.find(
            Conversation.id == PydanticObjectId(conversation_id),
            Conversation.owner_id == user.id,
        )
        .sort("-created_at")
        .to_list()
    )

    if not conversations:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return conversations[0]

@router.get("/conversations/")
async def get_conversations(
    user: User = Depends(get_current_user),
) -> list[Conversation]:
    if user.id is None:
        raise HTTPException(
            status_code=500,
            detail="Authenticated user has no ID",
        )

    conversations = (
        await Conversation.find(
            Conversation.owner_id == user.id,
        )
        .sort("-created_at")
        .to_list()
    )
    
    return conversations