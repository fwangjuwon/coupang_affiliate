import time
from dataclasses import dataclass, field
from typing import Any, Coroutine


@dataclass
class ToolCallRecord:
    tool_name: str
    input: dict
    output: Any
    status: str
    latency_ms: int


@dataclass
class ToolTrace:
    """Collects a ToolCallRecord per Tool invocation for one Agent run.

    Wrapping happens at the tool-function boundary (see app.agent.tools) rather
    than via LangChain callbacks, so the recorded shape matches exactly what
    agent_tool_logs stores -- no guessing at a callback API's payload shape.
    """

    records: list[ToolCallRecord] = field(default_factory=list)

    async def record(self, tool_name: str, input_data: dict, coro: Coroutine) -> Any:
        start = time.monotonic()
        try:
            result = await coro
        except Exception as exc:
            self.records.append(
                ToolCallRecord(
                    tool_name=tool_name,
                    input=input_data,
                    output={"error": str(exc)},
                    status="error",
                    latency_ms=int((time.monotonic() - start) * 1000),
                )
            )
            raise
        self.records.append(
            ToolCallRecord(
                tool_name=tool_name,
                input=input_data,
                output=result,
                status="success",
                latency_ms=int((time.monotonic() - start) * 1000),
            )
        )
        return result
