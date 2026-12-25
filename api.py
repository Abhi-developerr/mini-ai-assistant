from fastapi import FastAPI, UploadFile, HTTPException

from fastapi.middleware.cors import CORSMiddleware

from fastapi.responses import StreamingResponse

from pathlib import Path
from uuid import uuid4

from schemas import (
    ChatRequest,
    ChatResponse,
    ApprovalRequest,
    HistoryResponse
)

from agent_service import (
    run_agent,
    stream_agent,
    get_chat_history,
    exclusive_execution
)

from database import get_all_threads

from rag import index_documents, DOCUMENTS_DIR


app = FastAPI(
    title="Mini AI Research Assistant",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000"
    ],

    allow_credentials=False,

    allow_methods=["GET", "POST"],

    allow_headers=["*"]
)

@app.get("/health")
def health():

    return {
        "status": "running",
        "application": "Mini AI Research Assistant"
    }
    
@app.post("/threads", status_code=201)
def create_thread():

    return {
        "thread_id": str(uuid4())
    }    
    
@app.get("/threads")
def list_threads():

    with exclusive_execution():

        return {
            "threads": get_all_threads()
        }    
        
@app.get(
    "/threads/{thread_id}/messages",
    response_model=HistoryResponse
)
def chat_history(thread_id: str):

    return get_chat_history(thread_id)        

@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat(request: ChatRequest):

    return run_agent(request)

@app.post("/chat/stream")
def chat_stream(request: ChatRequest):

    return StreamingResponse(
        stream_agent(request),

        media_type="text/event-stream",

        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )