"""Agent 5: Query Execution Agent — safely executes validated read-only SQL with row and timeout limits."""
import sqlite3
import time
from typing import Any, Dict, List

from app.database.manager import db_manager
from app.models.schemas import QueryExecutionOutput, SQLValidationOutput


class QueryExecutionAgent:
    """Executes only validated read-only SQL queries with strict timeout and row limits."""

    def execute(
        self,
        dataset_id: str,
        validation: SQLValidationOutput,
        max_rows: int = 500,
        timeout_seconds: float = 5.0,
    ) -> QueryExecutionOutput:
        if not validation.is_safe:
            return QueryExecutionOutput(
                status="blocked",
                error_message="Query execution blocked by Security Agent due to policy violations.",
            )
        if not validation.is_valid:
            return QueryExecutionOutput(
                status="error",
                error_message="Query failed validation and cannot be executed.",
            )

        start_ts = time.perf_counter()
        conn = None
        try:
            conn = db_manager.get_readonly_connection(dataset_id, timeout_seconds=timeout_seconds)

            deadline = start_ts + timeout_seconds

            def _progress_timeout_handler() -> int:
                if time.perf_counter() > deadline:
                    return 1
                return 0

            conn.set_progress_handler(_progress_timeout_handler, 1000)

            cur = conn.cursor()
            cur.execute(validation.validated_sql)
            raw_rows = cur.fetchmany(max_rows + 1)
            duration_ms = round((time.perf_counter() - start_ts) * 1000.0, 2)

            columns = [desc[0] for desc in cur.description] if cur.description else []
            truncated = len(raw_rows) > max_rows
            bounded_rows = raw_rows[:max_rows]
            rows = [dict(r) for r in bounded_rows]

            # Detect when an ungrouped aggregate query returns 1 row of all NULLs/zeros because 0 underlying records matched
            if len(rows) == 1:
                r0 = rows[0]
                non_count_vals = [v for k, v in r0.items() if k != "order_count" and k != "row_count"]
                count_vals = [v for k, v in r0.items() if k in ("order_count", "row_count")]
                if non_count_vals and all(v is None for v in non_count_vals) and all((v or 0) == 0 for v in count_vals):
                    rows = []

            col_types: Dict[str, str] = {}
            for col in columns:
                sample_val = next((r[col] for r in rows if r.get(col) is not None), None)
                if isinstance(sample_val, float):
                    col_types[col] = "float"
                elif isinstance(sample_val, int):
                    col_types[col] = "integer"
                else:
                    col_types[col] = "string"

            if len(rows) == 0:
                return QueryExecutionOutput(
                    status="empty",
                    columns=columns,
                    column_types=col_types,
                    rows=[],
                    row_count=0,
                    truncated=False,
                    execution_time_ms=duration_ms,
                )

            return QueryExecutionOutput(
                status="success",
                columns=columns,
                column_types=col_types,
                rows=rows,
                row_count=len(rows),
                truncated=truncated,
                execution_time_ms=duration_ms,
            )
        except sqlite3.OperationalError as exc:
            duration_ms = round((time.perf_counter() - start_ts) * 1000.0, 2)
            msg = str(exc).lower()
            if "interrupted" in msg or duration_ms >= timeout_seconds * 1000.0:
                return QueryExecutionOutput(
                    status="timeout",
                    execution_time_ms=duration_ms,
                    error_message=f"Query exceeded execution timeout limit ({timeout_seconds}s) and was safely aborted.",
                )
            return QueryExecutionOutput(
                status="error",
                execution_time_ms=duration_ms,
                error_message="Database operational error during read-only query execution.",
            )
        except Exception:
            duration_ms = round((time.perf_counter() - start_ts) * 1000.0, 2)
            return QueryExecutionOutput(
                status="error",
                execution_time_ms=duration_ms,
                error_message="An unexpected error occurred while executing the query.",
            )
        finally:
            if conn is not None:
                conn.close()


query_execution_agent = QueryExecutionAgent()
