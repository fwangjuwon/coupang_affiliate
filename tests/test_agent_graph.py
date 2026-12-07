from datetime import date

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from app.agent.graph import build_agent_graph
from app.agent.tools import build_agent_tools
from app.domain.knowledge import KnowledgeChunkResult
from app.domain.performance import PerformancePeriod, PerformanceSummary
from app.services.coupang_service import CoupangService, FakeCoupangService


class _ScriptedChatModel:
    """A minimal stand-in for a LangChain chat model.

    Only implements what build_agent_graph actually calls: bind_tools(...) and
    invoke(messages). Returns pre-scripted AIMessages in order, so a graph run
    can be tested deterministically without hitting a real LLM.
    """

    def __init__(self, responses: list[AIMessage]):
        self._responses = list(responses)

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        return self._responses.pop(0)


class _FakeRetriever:
    def __init__(self, results: list[KnowledgeChunkResult]):
        self._results = results

    async def search(self, query: str) -> list[KnowledgeChunkResult]:
        return self._results


@pytest.mark.asyncio
async def test_agent_graph_calls_tool_then_returns_final_answer():
    tool_call = AIMessage(
        content="",
        tool_calls=[{"name": "search_knowledge_tool", "args": {"query": "여름 러닝용품"}, "id": "call_1"}],
    )
    final_answer = AIMessage(content="검색된 지식을 반영한 답변입니다.")
    llm = _ScriptedChatModel([tool_call, final_answer])

    service = FakeCoupangService()
    retriever = _FakeRetriever(
        [KnowledgeChunkResult(document="running_gear.md", category="categories", chunk="...", score=0.9)]
    )
    tools = build_agent_tools(service, retriever)

    graph = build_agent_graph(llm, tools)
    result = await graph.ainvoke({"messages": [HumanMessage(content="여름 러닝용품 뭘 밀어야 할까?")]})

    messages = result["messages"]
    assert messages[-1].content == "검색된 지식을 반영한 답변입니다."
    # human -> tool-call AIMessage -> ToolMessage -> final AIMessage
    assert len(messages) == 4
    assert isinstance(messages[2], ToolMessage)
    assert "running_gear.md" in messages[2].content


@pytest.mark.asyncio
async def test_agent_graph_responds_directly_when_no_tool_needed():
    final_answer = AIMessage(content="Tool 없이 바로 답할 수 있어요.")
    llm = _ScriptedChatModel([final_answer])

    service = FakeCoupangService()
    retriever = _FakeRetriever([])
    tools = build_agent_tools(service, retriever)

    graph = build_agent_graph(llm, tools)
    result = await graph.ainvoke({"messages": [HumanMessage(content="안녕")]})

    assert result["messages"][-1].content == "Tool 없이 바로 답할 수 있어요."
    assert len(result["messages"]) == 2


@pytest.mark.asyncio
async def test_agent_graph_surfaces_tool_failure_as_tool_message_not_a_crash():
    tool_call = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "get_performance_tool",
                "args": {"start_date": "2026-08-01", "end_date": "2026-08-27"},
                "id": "call_1",
            }
        ],
    )
    final_answer = AIMessage(content="실적 조회에 실패했다고 안내할게요.")
    llm = _ScriptedChatModel([tool_call, final_answer])

    # The real (non-fake) CoupangService raises because signing isn't implemented
    # without official API docs -- the graph must surface that as a ToolMessage,
    # not crash the whole run.
    service = CoupangService.from_settings()
    retriever = _FakeRetriever([])
    tools = build_agent_tools(service, retriever)

    graph = build_agent_graph(llm, tools)
    result = await graph.ainvoke({"messages": [HumanMessage(content="이번달 실적 알려줘")]})

    tool_message = result["messages"][2]
    assert isinstance(tool_message, ToolMessage)
    assert tool_message.status == "error"
    assert "must be implemented from official API docs" in tool_message.content
    assert result["messages"][-1].content == "실적 조회에 실패했다고 안내할게요."


@pytest.mark.asyncio
async def test_build_agent_tools_search_knowledge_delegates_to_retriever():
    retriever = _FakeRetriever(
        [KnowledgeChunkResult(document="instagram_content.md", category="marketing", chunk="...", score=0.8)]
    )
    service = FakeCoupangService()
    tools = build_agent_tools(service, retriever)
    search_tool = next(t for t in tools if t.name == "search_knowledge_tool")

    result = await search_tool.ainvoke({"query": "인스타 캡션"})

    assert result == [{"document": "instagram_content.md", "category": "marketing", "chunk": "...", "score": 0.8}]


@pytest.mark.asyncio
async def test_build_agent_tools_get_performance_delegates_to_service():
    expected = PerformanceSummary(
        period=PerformancePeriod(start=date(2026, 8, 1), end=date(2026, 8, 27)),
        clicks=100,
        orders=5,
        revenue=50000,
        commission=1500,
    )
    service = FakeCoupangService(performance=expected)
    tools = build_agent_tools(service, _FakeRetriever([]))
    performance_tool = next(t for t in tools if t.name == "get_performance_tool")

    result = await performance_tool.ainvoke({"start_date": "2026-08-01", "end_date": "2026-08-27"})

    assert result["clicks"] == 100
    assert result["orders"] == 5
