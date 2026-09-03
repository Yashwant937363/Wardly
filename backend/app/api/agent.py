from beanie import PydanticObjectId
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException

from app.agent.agent import run_agent
from app.auth.dependencies import get_current_user
from app.models.chat.conversation import Conversation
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