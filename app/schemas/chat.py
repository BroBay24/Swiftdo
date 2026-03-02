"""Schemas for chat endpoints."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Incoming protected chat message."""

    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    """Dummy response for protected chat endpoint."""

    platform: str
    identifier: str
    email: str
    message: str
    reply: str
