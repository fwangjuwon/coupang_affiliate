from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.tracing import ToolCallRecord
from app.models.database import AgentSession, AgentToolLog


async def save_agent_run(
    session: AsyncSession,
    *,
    session_id: str,
    user_query: str,
    final_answer: str | None,
    started_at: datetime,
    finished_at: datetime,
    status: str,
    tool_calls: list[ToolCallRecord],
) -> None:
    latency_ms = int((finished_at - started_at).total_seconds() * 1000)

    session.add(
        AgentSession(
            session_id=session_id,
            user_query=user_query,
            final_answer=final_answer,
            started_at=started_at,
            finished_at=finished_at,
            status=status,
            latency_ms=latency_ms,
        )
    )
    for call in tool_calls:
        session.add(
            AgentToolLog(
                session_id=session_id,
                tool_name=call.tool_name,
                input_json=call.input,
                output_json=call.output,
                status=call.status,
                latency_ms=call.latency_ms,
            )
        )
    await session.commit()


async def list_agent_sessions(session: AsyncSession, limit: int = 30) -> list[AgentSession]:
    rows = await session.execute(select(AgentSession).order_by(AgentSession.id.desc()).limit(limit))
    return list(rows.scalars().all())


async def get_agent_session(session: AsyncSession, session_id: str) -> tuple[AgentSession | None, list[AgentToolLog]]:
    session_row = (
        await session.execute(select(AgentSession).where(AgentSession.session_id == session_id))
    ).scalar_one_or_none()
    if session_row is None:
        return None, []

    tool_logs = (
        (await session.execute(select(AgentToolLog).where(AgentToolLog.session_id == session_id).order_by(AgentToolLog.id)))
        .scalars()
        .all()
    )
    return session_row, list(tool_logs)
