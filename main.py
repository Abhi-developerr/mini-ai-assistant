from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, MessagesState
from langgraph.graph import START, END

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")


def chatbot(state: MessagesState):
    response = llm.invoke(state["messages"])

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

    print("AI:", result["messages"][-1].content)