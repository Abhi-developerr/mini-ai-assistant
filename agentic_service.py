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


def prepare_input(request, config):

    snapshot = graph.get_state(config)

    pending = get_approval(snapshot)

    if isinstance(request, ApprovalRequest):

        if pending is None:

            raise HTTPException(
                status_code=409,
                detail="No pending approval."
            )

        if pending.interrupt_id != request.interrupt_id:

            raise HTTPException(
                status_code=409,
                detail="Approval request is no longer valid."
            )

        return Command(
            resume=request.decision
        )

    if pending is not None:

        raise HTTPException(
            status_code=409,
            detail="Resolve the pending approval first."
        )

    if snapshot.next:

        raise HTTPException(
            status_code=409,
            detail="Previous execution is incomplete."
        )

    if not request.message.strip():

        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty."
        )

    return {
        "messages": [
            {
                "role": "user",
                "content": request.message
            }
        ]
    }
    
    
def build_response(thread_id, config):

    snapshot = graph.get_state(config)

    approval = get_approval(snapshot)

    if approval:

        return ChatResponse(
            thread_id=thread_id,
            status="approval_required",
            approval=approval
        )

    messages = snapshot.values.get("messages", [])

    answer = ""

    if messages:

        answer = extract_text(
            messages[-1].content
        )

    return ChatResponse(
        thread_id=thread_id,
        status="completed",
        answer=answer
    )    
    
    def run_agent(request):

    config = create_config(request.thread_id)

    with exclusive_execution():

        inputs = prepare_input(request, config)

        graph.invoke(
            inputs,
            config=config
        )

        return build_response(
            request.thread_id,
            config
        )    
        
def get_chat_history(thread_id):

    config = create_config(thread_id)

    with exclusive_execution():

        snapshot = graph.get_state(config)

        history = []

        for message in snapshot.values.get("messages", []):

            if message.type == "human":

                history.append(
                    ChatMessage(
                        role="user",
                        content=extract_text(message.content)
                    )
                )

            elif (
                message.type == "ai"
                and not message.tool_calls
            ):

                history.append(
                    ChatMessage(
                        role="assistant",
                        content=extract_text(message.content)
                    )
                )

        return HistoryResponse(
            thread_id=thread_id,
            messages=history,
            approval=get_approval(snapshot)
        )       
        
        def sse_event(event_type, data):

    payload = json.dumps(
        data,
        ensure_ascii=False
    )

    return (
        f"event: {event_type}\n"
        f"data: {payload}\n\n"
    )
        
        
    def stream_agent(request):

    config = create_config(request.thread_id)

    try:

        with exclusive_execution():

            inputs = prepare_input(request, config)

            for mode, data in graph.stream(
                inputs,
                config=config,
                stream_mode=[
                    "messages",
                    "updates",
                    "custom"
                ]
            ):

                if mode == "messages":

                    chunk, metadata = data

                    if metadata.get("langgraph_node") != "chatbot":
                        continue

                    if getattr(chunk, "type", "") not in (
                        "AIMessageChunk", "ai"
                    ):
                        continue

                    text = extract_text(chunk.content)

                    if text:

                        yield sse_event(
                            "token",
                            {"text": text}
                        )

                elif mode == "updates":

                    update = data.get("chatbot")

                    if update:

                        for message in update.get("messages", []):

                            for call in getattr(
                                message, "tool_calls", []
                            ):

                                yield sse_event(
                                    "tool_call",
                                    {"name": call["name"]}
                                )

                    if "tools" in data:

                        yield sse_event(
                            "progress",
                            {"message": "Tool execution finished"}
                        )

                elif mode == "custom":

                    yield sse_event(
                        "progress",
                        {
                            "message": data.get("message", "")
                        }
                    )

            response = build_response(
                request.thread_id,
                config
            )

            if response.status == "approval_required":

                yield sse_event(
                    "approval_required",
                    response.model_dump(mode="json")
                )

            else:

                yield sse_event(
                    "done",
                    response.model_dump(mode="json")
                )

    except HTTPException as exc:

        yield sse_event(
            "error",
            {"message": exc.detail}
        )

    except GraphRecursionError:

        yield sse_event(
            "error",
            {"message": "Agent execution limit reached."}
        )

    except Exception:

        logger.exception("Agent streaming failed")

        yield sse_event(
            "error",
            {"message": "Agent execution failed."}
        )    