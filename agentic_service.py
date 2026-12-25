import json
import logging

from threading import Lock
from contextlib import contextmanager

from fastapi import HTTPException

from langgraph.types import Command
from langgraph.errors import GraphRecursionError

from main import graph, create_config

from schemas import (
    ChatRequest,
    ApprovalRequest,
    ChatResponse,
    ApprovalDetails,
    ChatMessage,
    HistoryResponse
)

logger = logging.getLogger(__name__)

execution_lock = Lock()


@contextmanager
def exclusive_execution():

    if not execution_lock.acquire(blocking=False):

        raise HTTPException(
            status_code=409,
            detail="Agent is busy. Please try again."
        )

    try:
        yield

    finally:
        execution_lock.release()
        
        
def extract_text(content):

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    return ""        

def get_approval(snapshot):

    for task in snapshot.tasks:

        for item in task.interrupts:

            return ApprovalDetails(
                interrupt_id=item.id,
                request=item.value
            )

    return None