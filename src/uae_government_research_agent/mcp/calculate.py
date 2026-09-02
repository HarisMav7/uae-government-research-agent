"""Deterministic numeric comparison and arithmetic. No LLM."""

from __future__ import annotations

import re

from uae_government_research_agent.mcp.errors import McpError
from uae_government_research_agent.mcp.types import CalculationRecord

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")

_OPERATORS: tuple[tuple[str, str], ...] = (
    ("greater than or equal", "gte"),
    ("less than or equal", "lte"),
    ("greater than", "gt"),
    ("less than", "lt"),
    ("not equal", "ne"),
    ("divided by", "div"),
    ("difference between", "sub"),
    ("sum of", "add"),
    ("multiplied by", "mul"),
    ("equal to", "eq"),
    ("equals", "eq"),
    ("compare", "compare"),
    ("plus", "add"),
    ("minus", "sub"),
    ("times", "mul"),
    ("+", "add"),
    ("*", "mul"),
    ("/", "div"),
    (">=", "gte"),
    ("<=", "lte"),
    (">", "gt"),
    ("<", "lt"),
    ("==", "eq"),
    ("!=", "ne"),
)


def run_calculation(query: str) -> CalculationRecord:
    """Parse numbers and an operator from the requirement text and compute."""
    text = " ".join(query.split())
    if not text:
        raise McpError("A calculation query is required.")
    numbers = [_parse_number(match) for match in _NUMBER.findall(text)]
    if len(numbers) < 2:
        raise McpError("A deterministic calculation requires at least two numbers.")
    left, right = numbers[0], numbers[1]
    operator = _detect_operator(text.lower())
    result = _apply(operator, left, right)
    expression = f"{_format_number(left)} {_operator_symbol(operator)} {_format_number(right)}"
    return CalculationRecord(
        left=_format_number(left),
        right=_format_number(right),
        operator=operator,
        result=result,
        expression=expression,
    )


def _detect_operator(text: str) -> str:
    for marker, operator in _OPERATORS:
        if marker in text:
            return operator
    return "compare"


def _apply(operator: str, left: int | float, right: int | float) -> str:
    if operator == "compare":
        equal = left == right
        greater = left > right
        difference = _format_number(_normalize(left - right))
        return (
            f"equal={str(equal).lower()}; "
            f"left_greater={str(greater).lower()}; "
            f"difference={difference}"
        )
    if operator == "add":
        return _format_number(_normalize(left + right))
    if operator == "sub":
        return _format_number(_normalize(left - right))
    if operator == "mul":
        return _format_number(_normalize(left * right))
    if operator == "div":
        if right == 0:
            raise McpError("Division by zero is not allowed.")
        return _format_number(_normalize(left / right))
    if operator == "eq":
        return str(left == right).lower()
    if operator == "ne":
        return str(left != right).lower()
    if operator == "gt":
        return str(left > right).lower()
    if operator == "gte":
        return str(left >= right).lower()
    if operator == "lt":
        return str(left < right).lower()
    if operator == "lte":
        return str(left <= right).lower()
    raise McpError(f"Unsupported operator {operator!r}.")


def _parse_number(raw: str) -> int | float:
    if "." in raw:
        return float(raw)
    return int(raw)


def _normalize(value: int | float) -> int | float:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _format_number(value: int | float) -> str:
    if isinstance(value, float):
        return format(value, "g")
    return str(value)


def _operator_symbol(operator: str) -> str:
    return {
        "add": "+",
        "sub": "-",
        "mul": "*",
        "div": "/",
        "eq": "==",
        "ne": "!=",
        "gt": ">",
        "gte": ">=",
        "lt": "<",
        "lte": "<=",
        "compare": "compare",
    }[operator]
