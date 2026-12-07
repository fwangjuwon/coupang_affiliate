from datetime import date

import pytest

from app.agent.tools import build_agent_tools
from app.agent.tracing import ToolTrace
from app.domain.knowledge import KnowledgeChunkResult
from app.domain.performance import PerformancePeriod, PerformanceSummary
from app.services.coupang_service import CoupangService, FakeCoupangService


class _FakeRetriever:
    def __init__(self, results: list[KnowledgeChunkResult]):
        self._results = results

    async def search(self, query: str) -> list[KnowledgeChunkResult]:
        return self._results


@pytest.mark.asyncio
async def test_tool_trace_records_success_with_latency():
    expected = PerformanceSummary(
        period=PerformancePeriod(start=date(2026, 8, 1), end=date(2026, 8, 27)),
        clicks=10,
        orders=1,
        revenue=1000,
        commission=30,
    )
    service = FakeCoupangService(performance=expected)
    trace = ToolTrace()
    tools = build_agent_tools(service, _FakeRetriever([]), trace=trace)
    performance_tool = next(t for t in tools if t.name == "get_performance_tool")

    await performance_tool.ainvoke({"start_date": "2026-08-01", "end_date": "2026-08-27"})

    assert len(trace.records) == 1
    record = trace.records[0]
    assert record.tool_name == "get_performance_tool"
    assert record.input == {"start_date": "2026-08-01", "end_date": "2026-08-27"}
    assert record.status == "success"
    assert record.output["clicks"] == 10
    assert record.latency_ms >= 0


@pytest.mark.asyncio
async def test_tool_trace_records_failure_without_swallowing_the_error():
    service = CoupangService.from_settings()  # not configured -> raises on call
    trace = ToolTrace()
    tools = build_agent_tools(service, _FakeRetriever([]), trace=trace)
    performance_tool = next(t for t in tools if t.name == "get_performance_tool")

    with pytest.raises(Exception):
        await performance_tool.ainvoke({"start_date": "2026-08-01", "end_date": "2026-08-27"})

    assert len(trace.records) == 1
    record = trace.records[0]
    assert record.status == "error"
    assert "error" in record.output


@pytest.mark.asyncio
async def test_tool_trace_records_multiple_calls_in_order():
    retriever = _FakeRetriever(
        [KnowledgeChunkResult(document="a.md", category=None, chunk="...", score=0.5)]
    )
    service = FakeCoupangService()
    trace = ToolTrace()
    tools = build_agent_tools(service, retriever, trace=trace)
    search_tool = next(t for t in tools if t.name == "search_knowledge_tool")

    await search_tool.ainvoke({"query": "first"})
    await search_tool.ainvoke({"query": "second"})

    assert [r.input["query"] for r in trace.records] == ["first", "second"]


@pytest.mark.asyncio
async def test_build_agent_tools_without_trace_still_works():
    service = FakeCoupangService()
    tools = build_agent_tools(service, _FakeRetriever([]))  # trace omitted entirely
    search_tool = next(t for t in tools if t.name == "search_knowledge_tool")

    result = await search_tool.ainvoke({"query": "x"})

    assert result == []
