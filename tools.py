from ddgs import DDGS
from ddgs.exceptions import DDGSException
from langchain_core.tools import tool
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo
from rag import retrieve_documents


@tool
def web_search(query: str) -> list | str:
    """Search the internet for current information."""

    try:
        return DDGS().text(
            query,
            max_results=5,
            backend="auto",
            region="in-en"
        )
    except DDGSException as exc:
        return f"Web search failed for {query!r}: {exc}"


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