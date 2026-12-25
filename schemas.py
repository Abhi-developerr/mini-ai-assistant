from typing import Literal
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    thread_id: str

    message: str = Field(
        min_length=1,
        max_length=20000
    )


class ApprovalRequest(BaseModel):

    thread_id: str

    interrupt_id: str

    decision: Literal["approve", "reject"]


class ApprovalDetails(BaseModel):

    interrupt_id: str

    request: dict


class ChatResponse(BaseModel):

    thread_id: str

    status: Literal["completed", "approval_required"]

    answer: str | None = None

    approval: ApprovalDetails | None = None


class ChatMessage(BaseModel):

    role: Literal["user", "assistant"]

    content: str


class HistoryResponse(BaseModel):

    thread_id: str

    messages: list[ChatMessage]

    approval: ApprovalDetails | None = None