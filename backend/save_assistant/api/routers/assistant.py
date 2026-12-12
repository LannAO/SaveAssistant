from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from save_assistant.api.deps import get_session, get_settings
from save_assistant.assistant import director
from save_assistant.assistant.providers import provider_from_settings
from save_assistant.core.config import Settings
from save_assistant.persistence.models import Conversation
from save_assistant.persistence.repo import require_save, scoped

router = APIRouter(tags=["assistant"])


def _provider(request: Request, settings: Settings):
    return request.app.state.provider_override or provider_from_settings(settings)


class ConversationIn(BaseModel):
    title: str | None = None


@router.post("/saves/{save_id}/conversations", status_code=201)
def new_conversation(save_id: str, body: ConversationIn, session: Session = Depends(get_session),
                     settings: Settings = Depends(get_settings)):
    c = director.start_conversation(session, save_id, body.title, settings.ai_provider)
    return {"id": c.id, "title": c.title, "created_at": c.created_at.isoformat()}


@router.get("/saves/{save_id}/conversations")
def list_conversations(save_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return [{"id": c.id, "title": c.title, "created_at": c.created_at.isoformat()}
            for c in session.scalars(scoped(Conversation, save_id).order_by(Conversation.created_at.desc()))]


@router.get("/saves/{save_id}/conversations/{conv_id}")
def get_conversation(save_id: str, conv_id: str, session: Session = Depends(get_session)):
    return {"id": conv_id, "messages": director.transcript(session, save_id, conv_id)}


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


@router.post("/saves/{save_id}/conversations/{conv_id}/messages")
def send(save_id: str, conv_id: str, body: MessageIn, request: Request,
         session: Session = Depends(get_session), settings: Settings = Depends(get_settings)):
    provider = _provider(request, settings)
    return director.chat(session, save_id, conv_id, body.text, provider, settings.analytics,
                         settings.ai_max_tool_rounds)
