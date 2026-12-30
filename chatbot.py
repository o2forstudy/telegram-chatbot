from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from tools import TOOLS


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


SYSTEM_PROMPT = (
    "You are a personal AI assistant. Use the add_numbers tool for integer "
    "addition. Never claim to have performed actions you cannot perform."
)


def build_chatbot(model, checkpointer=None):
    """Create a chatbot using the supplied memory checkpointer."""
    model_with_tools = model.bind_tools(TOOLS)

    def chat_node(state: ChatState):
        response = model_with_tools.invoke(
            [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        )
        return {"messages": [response]}

    graph = StateGraph(ChatState)
    graph.add_node("chat_node", chat_node)
    graph.add_node(
        "tools",
        ToolNode(TOOLS, handle_tool_errors="Tool failed. Check the arguments."),
    )

    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges(
        "chat_node", tools_condition, {"tools": "tools", END: END}
    )
    graph.add_edge("tools", "chat_node")

    if checkpointer is None:
        checkpointer = InMemorySaver()

    return graph.compile(checkpointer=checkpointer)
