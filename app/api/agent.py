import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel

from app.agent.graph import build_default_agent
from app.agent.tracing import ToolTrace
from app.models.database import get_sessionmaker
from app.repository.agent_repository import get_agent_session, list_agent_sessions, save_agent_run

router = APIRouter()


class AgentChatRequest(BaseModel):
    message: str


class ToolCallLog(BaseModel):
    tool: str
    args: dict


class AgentChatResponse(BaseModel):
    session_id: str
    answer: str
    tool_calls: list[ToolCallLog]


@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(payload: AgentChatRequest) -> AgentChatResponse:
    session_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)
    trace = ToolTrace()

    status = "success"
    final_answer: str | None = None
    try:
        agent = build_default_agent(trace=trace)
        result = await agent.ainvoke({"messages": [HumanMessage(content=payload.message)]})
        messages = result["messages"]
        final_answer = messages[-1].content
        tool_calls = [
            ToolCallLog(tool=call["name"], args=call["args"])
            for message in messages
            if isinstance(message, AIMessage)
            for call in message.tool_calls
        ]
    except Exception:
        status = "error"
        tool_calls = []
        raise
    finally:
        finished_at = datetime.now(timezone.utc)
        sessionmaker = get_sessionmaker()
        async with sessionmaker() as db_session:
            await save_agent_run(
                db_session,
                session_id=session_id,
                user_query=payload.message,
                final_answer=final_answer,
                started_at=started_at,
                finished_at=finished_at,
                status=status,
                tool_calls=trace.records,
            )

    return AgentChatResponse(session_id=session_id, answer=final_answer, tool_calls=tool_calls)


class ToolLogResponse(BaseModel):
    tool_name: str
    input: dict
    output: dict | list | None
    status: str
    latency_ms: int


class AgentSessionResponse(BaseModel):
    session_id: str
    user_query: str
    final_answer: str | None
    status: str
    latency_ms: int
    tool_logs: list[ToolLogResponse]


class AgentSessionSummary(BaseModel):
    session_id: str
    user_query: str
    status: str
    started_at: datetime


@router.get("/sessions", response_model=list[AgentSessionSummary])
async def get_session_list() -> list[AgentSessionSummary]:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as db_session:
        rows = await list_agent_sessions(db_session)
    return [
        AgentSessionSummary(
            session_id=row.session_id,
            user_query=row.user_query,
            status=row.status,
            started_at=row.started_at,
        )
        for row in rows
    ]


@router.get("/sessions/{session_id}", response_model=AgentSessionResponse)
async def get_session_trace(session_id: str) -> AgentSessionResponse:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as db_session:
        session_row, tool_logs = await get_agent_session(db_session, session_id)

    if session_row is None:
        raise HTTPException(status_code=404, detail="session not found")

    return AgentSessionResponse(
        session_id=session_row.session_id,
        user_query=session_row.user_query,
        final_answer=session_row.final_answer,
        status=session_row.status,
        latency_ms=session_row.latency_ms,
        tool_logs=[
            ToolLogResponse(
                tool_name=log.tool_name,
                input=log.input_json,
                output=log.output_json,
                status=log.status,
                latency_ms=log.latency_ms,
            )
            for log in tool_logs
        ],
    )
