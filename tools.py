from ddgs import DDGS
from langchain_core.tools import tool


@tool
def web_search(query: str) -> list:
    """Search the internet for latest and current information."""

    results = DDGS().text(
        query,
        max_results=5,
        backend="auto",
        region="in-en"
    )

    return results



if __name__ == "__main__":
    result = web_search.invoke({
        "query": "Latest Java version"
    })

    print(result)