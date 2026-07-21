# ABOUTME: SQL-generation interfaces: the generator protocol, an offline lookup generator
# ABOUTME: for tests and pre-generated candidate sets, and a Claude API implementation.
"""How candidate SQL gets produced.

A generator is anything with `generate(question, schema) -> str` (the
SQLGenerator protocol below). Two implementations ship here:

- LookupGenerator: returns SQL from a fixed mapping. Used as the offline test
  fixture, and by `t2s-evals run --candidates`, which scores SQL produced by
  any external system (a dumped batch from your own pipeline, a colleague's
  attempt, a previous model version). It performs no generation of its own.
- ClaudeGenerator: calls the Claude API. Requires the `anthropic` package and
  an ANTHROPIC_API_KEY in the environment; it is imported lazily so the rest
  of the harness works without either.
"""

from __future__ import annotations

import os
from typing import Protocol


class GenerationError(Exception):
    """Raised when a generator cannot produce SQL for a question."""


class SQLGenerator(Protocol):
    name: str

    def generate(self, question: str, schema: str, case_id: str | None = None) -> str: ...


class LookupGenerator:
    """Offline generator backed by a {case_id or question: sql} mapping."""

    name = "lookup"

    def __init__(self, mapping: dict[str, str]) -> None:
        self._mapping = mapping

    def generate(self, question: str, schema: str, case_id: str | None = None) -> str:
        for key in (case_id, question):
            if key is not None and key in self._mapping:
                return self._mapping[key]
        raise GenerationError(f"no candidate SQL for: {case_id or question}")


SYSTEM_PROMPT = (
    "You translate natural-language questions into DuckDB SQL. "
    "Reply with a single SQL statement and nothing else - no prose, no code fences. "
    "Use only the tables and columns in the provided schema."
)


class ClaudeGenerator:
    """Generation via the Claude API. Real calls only; no offline fallback."""

    name = "claude"

    def __init__(self, model: str = "claude-sonnet-5") -> None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise GenerationError("ANTHROPIC_API_KEY is not set")
        try:
            import anthropic
        except ImportError as exc:
            raise GenerationError(
                "the 'anthropic' package is required: uv add anthropic"
            ) from exc
        self._client = anthropic.Anthropic()
        self._model = model
        self.name = f"claude:{model}"

    def generate(self, question: str, schema: str, case_id: str | None = None) -> str:
        message = self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Schema:\n{schema}\n\nQuestion: {question}"}],
        )
        sql = "".join(block.text for block in message.content if block.type == "text").strip()
        if sql.startswith("```"):
            sql = sql.strip("`").removeprefix("sql").strip()
        if not sql:
            raise GenerationError(f"empty response for: {question}")
        return sql
