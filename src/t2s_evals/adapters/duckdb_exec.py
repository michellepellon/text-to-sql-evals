# ABOUTME: DuckDB execution backend: loads the bundled CSVs into an in-memory database,
# ABOUTME: executes SQL, and exports a schema description for generation prompts.
"""Execution backend for DuckDB.

The harness needs two things from a backend: execute SQL and describe the
schema. To adapt the pattern to another warehouse (Snowflake, BigQuery,
Postgres), implement these two methods against it.
"""

from __future__ import annotations

from pathlib import Path

import duckdb


class ExecutionError(Exception):
    """Raised when SQL fails to execute; the harness records it as a case failure."""


class DuckDBExecutor:
    def __init__(self) -> None:
        self._conn = duckdb.connect(":memory:")

    def load_csv_dir(self, data_dir: str | Path) -> list[str]:
        """Create one table per CSV file in data_dir; returns the table names."""
        data_dir = Path(data_dir)
        csvs = sorted(data_dir.glob("*.csv"))
        if not csvs:
            raise ExecutionError(f"no CSV files found in {data_dir}")
        tables = []
        for csv_path in csvs:
            table = csv_path.stem
            self._conn.execute(
                f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv_auto(?)",
                [str(csv_path)],
            )
            tables.append(table)
        return tables

    def execute(self, sql: str) -> tuple[list[str], list[tuple]]:
        """Run SQL and return (column_names, rows)."""
        try:
            cursor = self._conn.execute(sql)
            columns = [d[0] for d in cursor.description]
            return columns, cursor.fetchall()
        except duckdb.Error as exc:
            raise ExecutionError(str(exc)) from exc

    def schema_ddl(self) -> str:
        """Return a compact schema description suitable for a generation prompt."""
        _, rows = self.execute(
            """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'main'
            ORDER BY table_name, ordinal_position
            """
        )
        lines: list[str] = []
        current = None
        for table, column, dtype in rows:
            if table != current:
                lines.append(f"TABLE {table} (")
                current = table
            lines.append(f"  {column} {dtype}")
        return "\n".join(lines)
