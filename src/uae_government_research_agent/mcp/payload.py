"""JSON-serializable payloads for MCP protocol tool results."""

from __future__ import annotations

from typing import Any

from uae_government_research_agent.mcp.types import (
    CalculationRecord,
    McpToolResult,
    StructuredValue,
)


def tool_result_to_payload(result: McpToolResult) -> dict[str, Any]:
    """Copy an in-process tool result into a protocol JSON object."""
    payload: dict[str, Any] = {
        "tool_name": result.tool_name,
        "source_url": result.source_url,
        "source_title": result.source_title,
        "retrieved_at": result.retrieved_at.isoformat(),
        "content": result.content,
        "passages": list(result.passages),
        "structured_values": [
            {"label": item.label, "value": item.value, "unit": item.unit}
            for item in result.structured_values
        ],
        "metadata": [{"key": key, "value": value} for key, value in result.metadata],
    }
    if result.calculation is not None:
        payload["calculation"] = _calculation_payload(result.calculation)
    else:
        payload["calculation"] = None
    return payload


def _calculation_payload(record: CalculationRecord) -> dict[str, str]:
    return {
        "left": record.left,
        "right": record.right,
        "operator": record.operator,
        "result": record.result,
        "expression": record.expression,
    }


def payload_to_tool_result(payload: dict[str, Any]) -> McpToolResult:
    """Rebuild an in-process result from a protocol JSON object."""
    from datetime import datetime

    calculation = payload.get("calculation")
    record = None
    if isinstance(calculation, dict):
        record = CalculationRecord(
            left=str(calculation["left"]),
            right=str(calculation["right"]),
            operator=str(calculation["operator"]),
            result=str(calculation["result"]),
            expression=str(calculation["expression"]),
        )
    structured = tuple(
        StructuredValue(
            label=str(item["label"]),
            value=str(item["value"]),
            unit=item.get("unit"),
        )
        for item in payload.get("structured_values") or ()
    )
    metadata = tuple(
        (str(item["key"]), str(item["value"]))
        for item in payload.get("metadata") or ()
    )
    retrieved_at = datetime.fromisoformat(str(payload["retrieved_at"]))
    passages = tuple(str(item) for item in payload.get("passages") or ())
    return McpToolResult(
        tool_name=str(payload["tool_name"]),
        source_url=str(payload["source_url"]),
        source_title=payload.get("source_title"),
        retrieved_at=retrieved_at,
        content=str(payload["content"]),
        passages=passages,
        structured_values=structured,
        calculation=record,
        metadata=metadata,
    )
