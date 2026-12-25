from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, MessagesState
from langgraph.graph import START, END
from tools import web_search

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

tools = [web_search]

llm_with_tools = llm.bind_tools(tools)

def chatbot(state: MessagesState):
    response = llm_with_tools.invoke(state["messages"])

    return {
        "messages": [response]
    }


builder = StateGraph(MessagesState)

builder.add_node("chatbot", chatbot)

builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)

graph = builder.compile()


while True:
    question = input("You: ")

    if question.lower() == "exit":
        break

    result = graph.invoke({
        "messages": [
            {"role": "user", "content": question}
        ]
    })

    response = result["messages"][-1]

    print("Content:", response.content)
    print("Tool Calls:", response.tool_calls)