from fastapi import APIRouter, Depends
from app.core.deps import get_current_user
from app.schemas.chat import ChatRequest, ChatResponse
from app.db.models import User as UserModel
from app.services.confluence_service import ConfluenceService
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.deps import get_db
from app.rag.context_builder import AdvancedContextBuilder
from app.llm.client import LLMClient

router = APIRouter()

@router.post("/", response_model=ChatResponse)
async def chat(
    *,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
    chat_request: ChatRequest,
):
    """
    Main chat endpoint.
    """
    confluence_service = ConfluenceService(db)
    search_results = await confluence_service.search(user=current_user, request=chat_request)

    context_builder = AdvancedContextBuilder()
    context, sources, metadata = context_builder.build_context(
        query=chat_request.query,
        search_results=search_results,
    )

    llm_client = LLMClient()
    answer = await llm_client.generate_response(
        query=chat_request.query,
        context=context,
    )

    return {"answer": answer, "sources": sources, "metadata": metadata}
