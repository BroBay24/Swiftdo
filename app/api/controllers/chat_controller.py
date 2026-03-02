"""Protected dummy chat endpoint controller."""

from fastapi import APIRouter, Request

from app.schemas.chat import ChatRequest, ChatResponse


router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    """Dummy protected endpoint.

    Access is granted by SessionMiddleware after Redis session validation.
    """
    session = request.state.session
    return ChatResponse(
        platform=session["platform"],
        identifier=session["identifier"],
        email=session["email"],
        message=payload.message,
        reply="Pesan diterima. Endpoint /chat berhasil diakses dengan session valid.",
    )
