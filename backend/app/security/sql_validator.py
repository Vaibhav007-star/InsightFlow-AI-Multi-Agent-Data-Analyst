"""SQL Validation and Security Engine enforcing read-only access, injection defense, and schema verification."""
import re
from typing import Dict, List, Optional, Set, Tuple

from app.models.schemas import SchemaDiscoveryOutput, SQLValidationOutput

# Prohibited destructive or administrative SQL keywords
FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "ATTACH",
    "DETACH",
    "PRAGMA",
    "VACUUM",
    "REPLACE",
    "TRUNCATE",
    "GRANT",
    "REVOKE",
    "EXEC",
    "EXECUTE",
    "MERGE",
    "CALL",
    "LOAD_EXTENSION",
}

# Suspicious SQL injection patterns
INJECTION_PATTERNS = [
    (re.compile(r";\s*\S+", re.IGNORECASE), "Multiple stacked SQL statements are prohibited."),
    (re.compile(r"--.*?(DROP|DELETE|UPDATE|INSERT|ALTER|UNION|EXEC)", re.IGNORECASE), "Suspicious SQL comment payload detected."),
    (re.compile(r"/\*.*?\*/", re.DOTALL), "Block comments (/* ... */) are disallowed in analytical queries."),
    (re.compile(r"\bOR\b\s+['\"]?1['\"]?\s*=\s*['\"]?1['\"]?", re.IGNORECASE), "Tautology SQL injection pattern (OR 1=1) detected."),
    (re.compile(r"\bOR\b\s+['\"]?[a-zA-Z0-9]+['\"]?\s*=\s*['\"]?[a-zA-Z0-9]+['\"]?\s*--", re.IGNORECASE), "Comment-terminated tautology injection detected."),
    (re.compile(r"\bUNION\b\s+\bALL\b\s+\bSELECT\b.*?(sqlite_master|information_schema|pg_catalog)", re.IGNORECASE), "System catalog extraction via UNION SELECT is blocked."),
    (re.compile(r"\bsqlite_master\b|\bsqlite_temp_master\b|\bpg_shadow\b", re.IGNORECASE), "Direct querying of internal database catalog tables is blocked."),
    (re.compile(r"\bload_extension\s*\(", re.IGNORECASE), "SQLite load_extension() invocation is strictly forbidden."),
]

SQL_RESERVED_WORDS = {
    "SELECT", "FROM", "WHERE", "GROUP", "BY", "ORDER", "HAVING", "LIMIT", "OFFSET",
    "JOIN", "INNER", "LEFT", "RIGHT", "FULL", "OUTER", "CROSS", "ON", "AS", "AND",
    "OR", "NOT", "IN", "IS", "NULL", "LIKE", "BETWEEN", "CASE", "WHEN", "THEN",
    "ELSE", "END", "ASC", "DESC", "DISTINCT", "WITH", "OVER", "PARTITION", "ROW_NUMBER",
    "RANK", "DENSE_RANK", "LAG", "LEAD", "SUM", "AVG", "COUNT", "MIN", "MAX", "ROUND",
    "COALESCE", "IFNULL", "NULLIF", "CAST", "STRFTIME", "DATE", "DATETIME", "SUBSTR",
    "LOWER", "UPPER", "TRIM", "LENGTH", "ABS", "TOTAL", " TRUE", "FALSE", "UNION", "ALL",
    "EXISTS", "CAST", "REAL", "INTEGER", "TEXT", "FLOAT",
}


def strip_string_literals(sql: str) -> str:
    """Replace single-quoted string literals with placeholders before token inspection."""
    return re.sub(r"'([^']|'')*'", "'__STR__'", sql)


def extract_tables_and_aliases(sql: str) -> Tuple[List[str], Dict[str, str], Set[str]]:
    """
    Extract CTE names, referenced table names, and table aliases from a SELECT query.
    Returns (referenced_real_tables, alias_to_table_map, cte_names).
    """
    cleaned = strip_string_literals(sql)
    cte_names: Set[str] = set()
    for match in re.finditer(r"\b(?:WITH|,)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+AS\s*\(", cleaned, re.IGNORECASE):
        cte_names.add(match.group(1).lower())

    alias_map: Dict[str, str] = {}
    referenced_tables: List[str] = []

    table_pattern = re.compile(
        r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)(?:\s+(?:AS\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
        re.IGNORECASE,
    )
    for match in table_pattern.finditer(cleaned):
        tbl = match.group(1)
        alias = match.group(2)
        tbl_lower = tbl.lower()
        if tbl.upper() in SQL_RESERVED_WORDS:
            continue
        if tbl_lower not in cte_names:
            if tbl_lower not in [t.lower() for t in referenced_tables]:
                referenced_tables.append(tbl_lower)
        if alias and alias.upper() not in SQL_RESERVED_WORDS:
            alias_map[alias.lower()] = tbl_lower
        alias_map[tbl_lower] = tbl_lower

    return referenced_tables, alias_map, cte_names


def validate_sql_query(
    sql: str,
    schema: SchemaDiscoveryOutput,
    max_rows: int = 500,
) -> SQLValidationOutput:
    """
    Validate generated SQL for security, read-only compliance, schema grounding, and row limits.
    """
    raw_sql = (sql or "").strip()
    if not raw_sql:
        return SQLValidationOutput(
            is_valid=False,
            is_safe=True,
            validated_sql="",
            statement_type="EMPTY",
            syntax_errors=["Generated SQL query is empty."],
            enforced_row_limit=max_rows,
        )

    # Remove trailing semicolon if single statement
    if raw_sql.endswith(";"):
        raw_sql = raw_sql[:-1].strip()

    security_violations: List[str] = []
    schema_errors: List[str] = []
    syntax_errors: List[str] = []

    # 1. Check injection patterns
    for pattern, reason in INJECTION_PATTERNS:
        if pattern.search(raw_sql):
            security_violations.append(reason)

    # 2. Check statement starts with SELECT or WITH
    cleaned_no_Literals = strip_string_literals(raw_sql)
    tokens = re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", cleaned_no_Literals)
    if not tokens:
        return SQLValidationOutput(
            is_valid=False,
            is_safe=False,
            validated_sql=raw_sql,
            statement_type="UNKNOWN",
            syntax_errors=["No valid SQL tokens found."],
            enforced_row_limit=max_rows,
        )

    first_token = tokens[0].upper()
    if first_token not in {"SELECT", "WITH"}:
        security_violations.append(
            f"Unauthorized SQL statement type '{first_token}'. Only read-only SELECT and WITH queries are permitted."
        )

    # 3. Scan all tokens for forbidden DML/DDL/Admin keywords
    for tok in tokens:
        tok_upper = tok.upper()
        if tok_upper in FORBIDDEN_KEYWORDS:
            security_violations.append(f"Blocked prohibited SQL keyword: '{tok_upper}'.")

    if security_violations:
        return SQLValidationOutput(
            is_valid=False,
            is_safe=False,
            validated_sql=raw_sql,
            statement_type=first_token,
            security_violations=list(dict.fromkeys(security_violations)),
            enforced_row_limit=max_rows,
        )

    # 4. Validate tables and columns against SchemaDiscoveryOutput
    known_tables: Dict[str, Set[str]] = {
        t.table_name.lower(): {c.name.lower() for c in t.columns} for t in schema.tables
    }
    all_known_columns: Set[str] = set()
    for cols in known_tables.values():
        all_known_columns.update(cols)

    referenced_tables, alias_map, cte_names = extract_tables_and_aliases(raw_sql)

    if not referenced_tables and not cte_names:
        syntax_errors.append("Query must reference at least one valid table in a FROM clause.")

    for tbl in referenced_tables:
        if tbl not in known_tables:
            schema_errors.append(
                f"Referenced table '{tbl}' does not exist in dataset '{schema.dataset_id}'. "
                f"Available tables: {sorted(known_tables.keys())}."
            )

    # Extract select aliases so we don't flag them in ORDER BY / GROUP BY / outer SELECT
    select_aliases: Set[str] = set()
    for m in re.finditer(r"\bAS\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", cleaned_no_Literals, re.IGNORECASE):
        select_aliases.add(m.group(1).lower())

    # Check qualified column references (e.g. o.sales, p.category)
    referenced_columns: List[str] = []
    for m in re.finditer(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\b", cleaned_no_Literals):
        prefix = m.group(1).lower()
        col = m.group(2).lower()
        referenced_columns.append(f"{prefix}.{col}")
        resolved_table = alias_map.get(prefix, prefix)
        if resolved_table in known_tables:
            if col not in known_tables[resolved_table]:
                schema_errors.append(
                    f"Column '{col}' does not exist in table '{resolved_table}'. "
                    f"Available columns in '{resolved_table}': {sorted(known_tables[resolved_table])}."
                )

    # Check unqualified column identifiers when querying known tables without CTEs
    if not schema_errors and referenced_tables and not cte_names:
        valid_cols_for_query: Set[str] = set()
        for tbl in referenced_tables:
            valid_cols_for_query.update(known_tables.get(tbl, set()))

        for tok in tokens:
            tok_lower = tok.lower()
            tok_upper = tok.upper()
            if (
                tok_upper in SQL_RESERVED_WORDS
                or tok_lower in known_tables
                or tok_lower in alias_map
                or tok_lower in select_aliases
                or tok_lower in cte_names
                or tok_lower == "__str__"
            ):
                continue
            if tok_lower not in valid_cols_for_query:
                schema_errors.append(
                    f"Unknown column or identifier '{tok}' not found in referenced table(s) {referenced_tables}."
                )
            else:
                if tok_lower not in referenced_columns:
                    referenced_columns.append(tok_lower)

    # 5. Enforce LIMIT if absent or exceeding max_rows
    limit_match = re.search(r"\bLIMIT\s+(\d+)\b", raw_sql, re.IGNORECASE)
    validated_sql = raw_sql
    if limit_match:
        current_limit = int(limit_match.group(1))
        if current_limit > max_rows:
            validated_sql = re.sub(
                r"\bLIMIT\s+\d+\b", f"LIMIT {max_rows}", raw_sql, flags=re.IGNORECASE
            )
    else:
        validated_sql = f"{raw_sql}\nLIMIT {max_rows}"

    repair_suggestion: Optional[str] = None
    if schema_errors:
        repair_suggestion = (
            "Rewrite the SQL using only existing schema columns: "
            + "; ".join(f"{t}({', '.join(sorted(cols))})" for t, cols in known_tables.items())
        )

    is_valid = len(security_violations) == 0 and len(schema_errors) == 0 and len(syntax_errors) == 0
    return SQLValidationOutput(
        is_valid=is_valid,
        is_safe=len(security_violations) == 0,
        validated_sql=validated_sql,
        statement_type=first_token,
        referenced_tables=referenced_tables,
        referenced_columns=referenced_columns,
        security_violations=security_violations,
        schema_errors=schema_errors,
        syntax_errors=syntax_errors,
        enforced_row_limit=max_rows,
        repair_suggestion=repair_suggestion,
    )
