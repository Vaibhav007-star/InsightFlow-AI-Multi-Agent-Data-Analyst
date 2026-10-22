"""Agent 4: SQL Validation and Security Agent — validates SQL syntax, schema compliance, and security."""
import sqlite3
from typing import Optional

from app.database.manager import db_manager
from app.models.schemas import SchemaDiscoveryOutput, SQLValidationOutput
from app.security.sql_validator import validate_sql_query


class SQLValidationAgent:
    """Enforces read-only security rules, schema grounding, and SQLite query plan validation."""

    def validate(
        self,
        sql: str,
        schema: SchemaDiscoveryOutput,
        max_rows: int = 500,
    ) -> SQLValidationOutput:
        result = validate_sql_query(sql=sql, schema=schema, max_rows=max_rows)
        if not result.is_valid or not result.is_safe:
            return result

        # Run EXPLAIN QUERY PLAN on read-only connection to verify SQL syntax & column resolution
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = db_manager.get_readonly_connection(schema.dataset_id)
            conn.execute(f"EXPLAIN QUERY PLAN {result.validated_sql}")
        except sqlite3.Error as exc:
            err_msg = str(exc)
            result.is_valid = False
            if "no such column" in err_msg.lower() or "no such table" in err_msg.lower():
                result.schema_errors.append(f"Database schema check failed: {err_msg}")
            else:
                result.syntax_errors.append(f"SQL syntax check failed: {err_msg}")
            result.repair_suggestion = (
                f"Fix SQL error '{err_msg}' using only valid columns from tables {[t.table_name for t in schema.tables]}."
            )
        finally:
            if conn is not None:
                conn.close()

        return result


sql_validation_agent = SQLValidationAgent()
