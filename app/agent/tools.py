from datetime import date

from langchain_core.tools import BaseTool, StructuredTool, tool

from app.agent.tracing import ToolTrace
from app.rag.retriever import KnowledgeRetriever
from app.services.coupang_service import CoupangService
from app.tools.coupang_best import BEST_CATEGORIES, get_best_products
from app.tools.coupang_deeplink import create_deeplink
from app.tools.coupang_performance import get_performance
from app.tools.rag_search import search_knowledge


def build_agent_tools(
    service: CoupangService,
    retriever: KnowledgeRetriever,
    trace: ToolTrace | None = None,
) -> list[BaseTool]:
    """Bind the project's Coupang + RAG tools to concrete service instances.

    The underlying app.tools.* functions take a service/retriever argument that
    the LLM has no business supplying, so each wrapper here closes over the
    injected instance and only exposes the LLM-facing arguments. When `trace`
    is given, every call's input/output/latency/status is recorded onto it for
    Observability -- see app/repository/agent_repository.py for persistence.
    """

    async def _run(tool_name: str, input_data: dict, coro):
        if trace is None:
            return await coro
        return await trace.record(tool_name, input_data, coro)

    @tool
    async def get_performance_tool(start_date: date, end_date: date) -> dict:
        """쿠팡 파트너스 실적(클릭, 주문, 매출, 수수료)을 기간별로 조회한다.
        최근 실적, 전환율, 성과 분석이 필요할 때 사용한다."""

        async def call():
            result = await get_performance(start_date, end_date, service)
            return result.model_dump(mode="json")

        input_data = {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()}
        return await _run("get_performance_tool", input_data, call())

    @tool
    async def create_deeplink_tool(url: str) -> dict:
        """쿠팡 상품 URL을 파트너스 추적용 딥링크로 변환한다.
        사용자가 명시적으로 딥링크 생성을 요청했을 때만 사용하고,
        여러 상품을 한 번에 대량으로 변환하지 않는다."""

        async def call():
            result = await create_deeplink(url, service)
            return result.model_dump(mode="json")

        return await _run("create_deeplink_tool", {"url": url}, call())

    @tool
    async def search_knowledge_tool(query: str) -> list[dict]:
        """콘텐츠 전략, 카테고리별 구매 포인트, 파트너스 운영 규정 등
        정성적인 운영 노하우를 검색한다. 실시간 데이터가 아니라
        가이드/기준/규칙이 필요할 때 사용한다."""

        async def call():
            results = await search_knowledge(query, retriever)
            return [item.model_dump() for item in results]

        return await _run("search_knowledge_tool", {"query": query}, call())

    category_list = ", ".join(f"{code}={name}" for code, name in BEST_CATEGORIES.items())

    async def best_products(category_id: int, limit: int = 5) -> list[dict]:
        async def call():
            products = await get_best_products(category_id, service, limit)
            return [item.model_dump(mode="json") for item in products]

        return await _run("get_best_products_tool", {"category_id": category_id, "limit": limit}, call())

    get_best_products_tool = StructuredTool.from_function(
        coroutine=best_products,
        name="get_best_products_tool",
        description=(
            "쿠팡의 카테고리별 베스트 상품(순위, 이름, 가격, 파트너스 링크)을 조회한다. "
            "인기 상품, 잘 팔리는 상품, 홍보할 상품 후보를 물을 때 사용한다. "
            "partner_url은 이미 파트너스 추적 링크이므로 딥링크로 다시 변환하지 않는다. "
            f"category_id 목록: {category_list}"
        ),
    )

    return [
        get_best_products_tool,
        get_performance_tool,
        create_deeplink_tool,
        search_knowledge_tool,
    ]
