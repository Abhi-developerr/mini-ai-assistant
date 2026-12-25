# Mini AI Assistant

Mini AI Assistant is a full-stack research chatbot powered by Google Gemini and LangGraph. It supports streamed chat responses, persistent conversations, web search, calculator and date tools, PDF document search with RAG, specialized research agents, and human approval before sensitive actions.

## Features

- Persistent chat threads stored in SQLite
- Streaming responses over Server-Sent Events (SSE)
- Web research with source URLs
- PDF upload, indexing, and page-aware document retrieval
- Multi-agent research for web, document, or combined analysis
- Human approval for the `save_note` tool
- React/Vite chat interface with conversation history
- FastAPI REST API and interactive API documentation
- Optional terminal-based chat interface

## Tech Stack

**Backend**

- Python
- FastAPI and Uvicorn
- LangChain and LangGraph
- Google Gemini and Gemini embeddings
- SQLite and LangGraph SQLite checkpointer
- PyPDF and DDGS

**Frontend**

- React
- Vite
- React Markdown
- Lucide React

## Project Structure

```text
mini-ai-assistant/
├── api.py              # FastAPI application and REST/SSE endpoints
├── agent_service.py    # Agent execution, streaming, approvals, and history
├── main.py             # LangGraph chat workflow and terminal interface
├── agents.py           # Specialized web/document research sub-agents
├── tools.py            # Web search, calculator, datetime, RAG, and note tools
├── rag.py              # PDF loading, splitting, embeddings, and retrieval
├── database.py         # SQLite connection and thread persistence
├── schemas.py          # Pydantic API request/response models
├── chatbot.db          # SQLite conversation database
├── documents/          # Uploaded PDF documents
└── frontend/
    ├── src/
    │   ├── App.jsx     # Main React interface
    │   └── api.js      # Backend API and SSE client
    └── package.json
```

## Prerequisites

- Python 3.10 or later
- Node.js 18 or later
- A Google Gemini API key

## Backend Setup

From the project root:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install fastapi uvicorn python-dotenv pydantic pypdf ddgs langchain langchain-core langchain-community langchain-text-splitters langchain-google-genai langgraph langgraph-checkpoint-sqlite
```

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
```

Do not commit the `.env` file or share your API key.

Start the API server:

```powershell
uvicorn api:app --reload
```

The API will be available at:

- Backend: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Frontend Setup

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal, usually http://localhost:5173.

The frontend uses `VITE_API_URL` when configured. Otherwise, it connects to `http://127.0.0.1:8000`.

To change the API URL, create `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

## Terminal Interface

The backend also includes an interactive CLI:

```powershell
python main.py
```

Available commands:

| Command | Description |
|---|---|
| `/new` | Start a new conversation |
| `/chats` | List saved conversations |
| `/resume` | Resume a previous conversation |
| `/history` | Show the current conversation |
| `/index` | Index PDFs in `documents/` |
| `/pending` | Inspect a pending approval |
| `/id` | Print the current thread ID |
| `exit` | Close the application |

## Using PDF Documents

1. Upload a PDF through the frontend, or place a readable PDF in `documents/`.
2. The upload endpoint validates and indexes the PDF automatically.
3. Use **Rebuild index** or `/index` to rebuild the in-memory vector index.
4. Ask a question that references the document content.

PDF uploads are limited to 10 MB and must contain readable text. The vector index is rebuilt into memory; restart-dependent state is not persisted beyond the running process.

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Check service status |
| `POST` | `/threads` | Create a conversation thread |
| `GET` | `/threads` | List conversation threads |
| `GET` | `/threads/{thread_id}/messages` | Retrieve conversation history |
| `POST` | `/chat` | Run a chat request |
| `POST` | `/chat/stream` | Stream a chat response |
| `POST` | `/approval` | Approve or reject a pending action |
| `POST` | `/approval/stream` | Stream the approval result |
| `POST` | `/upload` | Upload and index a PDF |
| `POST` | `/index` | Rebuild the document index |

## Approval Flow

Saving a note is a sensitive action. When the agent requests `save_note`, execution pauses and the API returns an approval payload. The user must approve or reject the action before it can continue.

The frontend shows a concise action summary and note preview, without exposing the raw backend approval payload, and provides **Approve** and **Reject** controls. Each note should be assembled and saved in one tool call.

## Build and Lint

Build the frontend:

```powershell
cd frontend
npm run build
```

Run frontend lint checks:

```powershell
npm run lint
```

Preview the production frontend:

```powershell
npm run preview
```
