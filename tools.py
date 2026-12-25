from ddgs import DDGS
from ddgs.exceptions import DDGSException
from langchain_core.tools import tool
from langgraph.config import get_stream_writer
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo
from rag import retrieve_documents


@tool
def web_search(query: str) -> list:
    """Search the internet for current information."""

    try:
        writer = get_stream_writer()

    except RuntimeError:
        # Allow independent tool testing
        writer = lambda event: None

    writer({
        "tool": "web_search",
        "status": "started",
        "message": f"Searching the web: {query}"
    })

    try:

        results = DDGS().text(
            query,
            max_results=5,
            backend="auto",
            region="in-en"
        )

        writer({
            "tool": "web_search",
            "status": "completed",
            "message": f"Found {len(results)} results"
        })

        return results

    except Exception:

        writer({
            "tool": "web_search",
            "status": "failed",
            "message": "Web search failed"
        })

        return [{
            "error": "Unable to retrieve search results."
        }]


@tool
def calculator(
    a: float,
    b: float,
    operation: Literal["add", "subtract", "multiply", "divide"]
) -> float | str:
    """Perform arithmetic calculations on two numbers."""

    if operation == "add":
        return a + b

    elif operation == "subtract":
        return a - b

    elif operation == "multiply":
        return a * b

    elif operation == "divide":

        if b == 0:
            return "Error: Division by zero"

        return a / b

    return "Invalid operation"


@tool
def get_current_datetime() -> str:
    """Get the current date and time in India."""

    now = datetime.now(ZoneInfo("Asia/Kolkata"))

    return now.strftime("%d %B %Y, %I:%M:%S %p")


@tool
def search_documents(query: str) -> list | dict:
    """
    Search the user's indexed PDF documents for relevant
    information. Use this tool when the user asks about
    uploaded documents, study notes, or PDF content.
    """

    return retrieve_documents(query)

from pathlib import Path


@tool
def save_note(content: str) -> str:
    """Append one complete research note to the local notes.txt file."""

    file_path = Path(__file__).parent / "notes.txt"

    with file_path.open("a", encoding="utf-8") as file:
        file.write(content + "\n\n")

    return "Note successfully saved to notes.txt."