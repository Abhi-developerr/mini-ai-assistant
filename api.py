from fastapi import FastAPI, UploadFile, HTTPException

import re
import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from langgraph.errors import GraphRecursionError
from io import BytesIO
from pypdf import PdfReader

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
    
@app.post(
    "/approval",
    response_model=ChatResponse
)
def approve_action(request: ApprovalRequest):

    return run_agent(request)


@app.post("/approval/stream")
def approve_action_stream(request: ApprovalRequest):

    return StreamingResponse(
        stream_agent(request),

        media_type="text/event-stream",

        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )    
    
MAX_PDF_SIZE = 10 * 1024 * 1024


@app.post("/upload")
def upload_document(file: UploadFile):

    original_name = file.filename or ""

    if not original_name.lower().endswith(".pdf"):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    data = file.file.read(MAX_PDF_SIZE + 1)

    if len(data) > MAX_PDF_SIZE:

        raise HTTPException(
            status_code=413,
            detail="PDF must be smaller than 10 MB."
        )

    if not data.startswith(b"%PDF-"):

        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    safe_name = re.sub(
        r"[^a-zA-Z0-9._-]",
        "_",
        Path(original_name).name
    )

    filename = f"{uuid4().hex[:8]}_{safe_name}"

    destination = DOCUMENTS_DIR / filename

    with exclusive_execution():

        try:

            reader = PdfReader(BytesIO(data))

            has_text = any(
                (page.extract_text() or "").strip()
                for page in reader.pages
            )

            if not has_text:

                raise HTTPException(
                    status_code=400,
                    detail="PDF contains no readable text."
                )

            destination.write_bytes(data)

            result = index_documents()

            return {
                "filename": filename,
                "status": "indexed",
                "message": result
            }

        except HTTPException:

            raise

        except Exception:

            destination.unlink(missing_ok=True)

            raise HTTPException(
                status_code=500,
                detail="PDF indexing failed."
            )    
            
@app.post("/index")
def rebuild_index():

    with exclusive_execution():

        return {
            "message": index_documents()
        }            
        
@app.exception_handler(GraphRecursionError)
def recursion_error_handler(request: Request, exc):

    return JSONResponse(
        status_code=422,
        content={
            "detail": "Agent execution limit reached."
        }
    )


@app.exception_handler(Exception)
def global_exception_handler(request: Request, exc):

    logging.exception("Application error")

    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred."
        }
    )        