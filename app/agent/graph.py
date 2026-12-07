from typing import Annotated, Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from typing_extensions import TypedDict

from app.agent.prompts import build_system_prompt
from app.agent.tools import build_agent_tools
from app.agent.tracing import ToolTrace
from app.core.config import get_settings
from app.rag.retriever import KnowledgeRetriever
from app.services.coupang_service import CoupangService


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def build_agent_graph(llm: Any, tools: list[BaseTool]):
    """Wire an LLM + tool set into the Agent / Tool loop.

    `llm` only needs to support `.bind_tools(tools)` and the bound object's
    `.invoke(messages)` — this is intentionally duck-typed so tests can pass a
    small scripted stand-in instead of a real chat model.
    """
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: AgentState) -> dict:
        system_message = SystemMessage(content=build_system_prompt())
        response = llm_with_tools.invoke([system_message, *state["messages"]])
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()


def build_default_agent(trace: ToolTrace | None = None) -> Any:
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured.")

    llm: BaseChatModel = ChatOpenAI(
        model=settings.agent_model,
        api_key=settings.openai_api_key,
        temperature=0,
    )
    service = CoupangService.from_settings()
    retriever = KnowledgeRetriever.from_settings()
    tools = build_agent_tools(service, retriever, trace=trace)
    return build_agent_graph(llm, tools)
