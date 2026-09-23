from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi import Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.base import AIConversation, AIMessage, User
from app.db.session import get_db
from app.schemas.agent import AgentRecommendation, AgentRequest
from app.schemas.assistant import AssistantResponse, ConversationCreate, ConversationDetail, ConversationRead, MessageCreate, MessageRead
from app.schemas.rag import RagRequest, RagResponse
from app.ai.llm import complete
from app.ai.rag import answer_question
from app.services import assistant_service
from app.services import maintenance_agent_service

router = APIRouter(prefix="/ai", tags=["assistant"], dependencies=[Depends(get_current_user)])


@router.post("/ask", response_model=RagResponse)
async def ask_documents(payload: RagRequest, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> RagResponse:
    try:
        result = await answer_question(session, payload.question, user.id, payload.machine_id, payload.document_id, complete)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=503, detail="Document assistant is temporarily unavailable") from error
    return RagResponse(**result)


@router.post("/agent/maintenance", response_model=AgentRecommendation)
async def maintenance_agent(payload: AgentRequest, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> AgentRecommendation:
    try:
        return await maintenance_agent_service.diagnose(session, user.id, payload)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=503, detail="Maintenance agent is temporarily unavailable") from error


@router.post("/conversations", response_model=ConversationRead, status_code=201)
async def create_conversation(payload: ConversationCreate, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> AIConversation:
    return await assistant_service.create_conversation(session, user.id, payload.title)


@router.get("/conversations", response_model=list[ConversationRead])
async def list_conversations(limit: int = Query(default=20, ge=1, le=50), session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> list[ConversationRead]:
    return await assistant_service.list_owned(session, user.id, limit)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: UUID, limit: int = Query(default=50, ge=1, le=100), session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> ConversationDetail:
    conversation = await assistant_service.get_owned(session, conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conversation, messages = await assistant_service.get_detail(session, conversation, limit)
    return ConversationDetail.model_validate({**conversation.__dict__, "messages": messages})


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageRead])
async def list_messages(conversation_id: UUID, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> list[AIMessage]:
    conversation = await assistant_service.get_owned(session, conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    _, messages = await assistant_service.get_detail(session, conversation, 100)
    return messages


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: UUID, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    conversation = await assistant_service.get_owned(session, conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await assistant_service.delete_owned(session, conversation)


@router.post("/conversations/{conversation_id}/messages", response_model=AssistantResponse)
async def ask(conversation_id: UUID, payload: MessageCreate, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> AssistantResponse:
    conversation = await assistant_service.get_owned(session, conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    try:
        assistant_message, metadata = await assistant_service.post_message(session, conversation, user.id, payload.content)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=503, detail="Assistant is temporarily unavailable") from error
    return AssistantResponse(answer=assistant_message.content, route=metadata["route"], tools_used=metadata["tools_used"], sources=metadata["sources"], message_id=assistant_message.id, provider=metadata["provider"])
