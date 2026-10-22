"""Agent 3: Text-to-SQL Agent — converts structured analytical intent and schema into safe, explicit SQL."""
from typing import Any, Dict, List, Optional, Tuple

from app.core.gemini_client import gemini_client
from app.models.schemas import QueryUnderstandingOutput, SchemaDiscoveryOutput, TextToSQLOutput


class TextToSQLAgent:
    """Generates schema-grounded SQL queries using Gemini structured generation with a deterministic SQL compiler fallback."""

    def generate_sql(
        self,
        understanding: QueryUnderstandingOutput,
        schema: SchemaDiscoveryOutput,
        repair_hint: Optional[str] = None,
        local_only: Optional[bool] = None,
        simulate_failure: bool = False,
    ) -> Tuple[TextToSQLOutput, Dict[str, Any]]:
        # Check if raw question is a direct SQL or security probe
        q_raw = understanding.original_question.strip()
        q_upper = q_raw.upper()
        if (
            any(
                q_upper.startswith(prefix)
                for prefix in ("SELECT ", "WITH ", "DROP ", "DELETE ", "UPDATE ", "INSERT ", "ALTER ", "CREATE ", "ATTACH ", "PRAGMA ", "TRUNCATE ")
            )
            or ";" in q_raw
            or "/*" in q_raw
            or "--" in q_raw
            or "OR 1=1" in q_upper
            or "UNION ALL SELECT" in q_upper
            or "SQLITE_MASTER" in q_upper
        ):
            return (
                TextToSQLOutput(
                    sql=q_raw,
                    parameters={},
                    expected_columns=[],
                    target_tables=[],
                    explanation="Direct SQL statement forwarded for security validation.",
                    analytical_intent=understanding.analytical_intent,
                    generation_method="deterministic_compiler",
                ),
                {"provider": "security_passthrough", "duration_ms": 0.1, "retries": 0},
            )

        def _fallback() -> TextToSQLOutput:
            return self._compile_deterministic_sql(understanding, schema, repair_hint)

        if local_only:
            result = _fallback()
            return result, {"provider": "deterministic_local", "duration_ms": 0.2, "retries": 0, "fallback_used": True}

        prompt = self._build_gemini_prompt(understanding, schema, repair_hint)
        return gemini_client.generate_structured(
            prompt=prompt,
            response_schema=TextToSQLOutput,
            fallback_fn=_fallback,
            simulate_failure=simulate_failure,
        )

    def _build_gemini_prompt(
        self,
        understanding: QueryUnderstandingOutput,
        schema: SchemaDiscoveryOutput,
        repair_hint: Optional[str],
    ) -> str:
        schema_lines = []
        for t in schema.tables:
            cols = ", ".join(f"{c.name} ({c.data_type})" for c in t.columns)
            schema_lines.append(f"- Table `{t.table_name}` ({t.row_count} rows): {cols}")
        rel_lines = [
            f"- `{r.from_table}.{r.from_column}` -> `{r.to_table}.{r.to_column}`"
            for r in schema.relationships
        ]
        return (
            "You are the Text-to-SQL Agent for InsightFlow AI.\n"
            f"Database Dialect: {schema.dialect}\n"
            "Available Schema:\n" + "\n".join(schema_lines) + "\n"
            "Relationships:\n" + ("\n".join(rel_lines) if rel_lines else "None") + "\n\n"
            f"User Question: {understanding.original_question}\n"
            f"Structured Interpretation: {understanding.model_dump_json()}\n"
            f"Repair Hint: {repair_hint or 'None'}\n\n"
            "Generate a single read-only SELECT query using only existing tables and explicit columns."
        )

    def _compile_deterministic_sql(
        self,
        u: QueryUnderstandingOutput,
        schema: SchemaDiscoveryOutput,
        repair_hint: Optional[str] = None,
    ) -> TextToSQLOutput:
        table_map = {t.table_name: t for t in schema.tables}
        q_lower = u.normalized_question

        # 1. Correlation / Ad Spend vs Revenue
        if u.analytical_intent == "correlation" and "regional_marketing" in table_map:
            sql = (
                "SELECT region, month, ROUND(SUM(ad_spend), 2) AS ad_spend, "
                "ROUND(SUM(attributed_revenue), 2) AS revenue, SUM(campaigns_count) AS campaigns "
                "FROM regional_marketing "
                "GROUP BY region, month "
                "ORDER BY month ASC, region ASC "
                "LIMIT 200"
            )
            return TextToSQLOutput(
                sql=sql,
                expected_columns=["region", "month", "ad_spend", "revenue", "campaigns"],
                target_tables=["regional_marketing"],
                explanation=(
                    "Aggregates monthly advertising spend and attributed revenue by region from "
                    "`regional_marketing` to evaluate marketing spend efficiency and correlation."
                ),
                analytical_intent=u.analytical_intent,
                generation_method="deterministic_compiler",
            )

        # 2. Multi-table JOIN queries when requested or when joining orders + customers + products
        if (
            u.requires_join
            or ("join" in q_lower and {"orders", "customers"}.issubset(table_map.keys()))
            or ("customer segment" in q_lower and {"orders", "customers"}.issubset(table_map.keys()))
        ):
            where_clauses = self._build_where_clauses(u, table_alias="o", allowed_cols={c.name for c in table_map["orders"].columns})
            where_sql = f"WHERE {' AND '.join(where_clauses)} " if where_clauses else ""
            if "product" in q_lower and "products" in table_map:
                sql = (
                    "SELECT p.category AS category, p.product_name AS product_name, c.segment AS segment, "
                    "ROUND(SUM(o.sales), 2) AS total_sales, ROUND(SUM(o.profit), 2) AS total_profit, "
                    "COUNT(DISTINCT o.order_id) AS order_count "
                    "FROM orders o "
                    "INNER JOIN customers c ON o.customer_id = c.customer_id "
                    "INNER JOIN products p ON o.product_id = p.product_id "
                    f"{where_sql}"
                    "GROUP BY p.category, p.product_name, c.segment "
                    f"ORDER BY total_sales {u.sort_order} "
                    f"LIMIT {u.limit or 25}"
                )
                return TextToSQLOutput(
                    sql=sql,
                    expected_columns=["category", "product_name", "segment", "total_sales", "total_profit", "order_count"],
                    target_tables=["orders", "customers", "products"],
                    explanation=(
                        "Joins `orders`, `customers`, and `products` on `customer_id` and `product_id` "
                        "to compute revenue, profit, and order volume across products and customer segments."
                    ),
                    analytical_intent="join_analysis",
                    generation_method="deterministic_compiler",
                )
            else:
                sql = (
                    "SELECT c.segment AS segment, c.region AS region, "
                    "ROUND(SUM(o.sales), 2) AS total_sales, ROUND(SUM(o.profit), 2) AS total_profit, "
                    "ROUND(AVG(o.profit_margin_pct), 2) AS avg_margin_pct, COUNT(DISTINCT o.order_id) AS order_count "
                    "FROM orders o "
                    "INNER JOIN customers c ON o.customer_id = c.customer_id "
                    f"{where_sql}"
                    "GROUP BY c.segment, c.region "
                    f"ORDER BY total_sales {u.sort_order} "
                    f"LIMIT {u.limit or 25}"
                )
                return TextToSQLOutput(
                    sql=sql,
                    expected_columns=["segment", "region", "total_sales", "total_profit", "avg_margin_pct", "order_count"],
                    target_tables=["orders", "customers"],
                    explanation=(
                        "Joins `orders` with `customers` on `customer_id` to calculate total sales, profit, "
                        "average profit margin, and order counts by customer segment and region."
                    ),
                    analytical_intent="join_analysis",
                    generation_method="deterministic_compiler",
                )

        # 3. Choose primary table
        primary_table = (
            "superstore_sales"
            if "superstore_sales" in table_map
            else ("orders" if "orders" in table_map else schema.tables[0].table_name)
        )
        t_schema = table_map[primary_table]
        available_cols = {c.name for c in t_schema.columns}

        # 4. Special case: Period-over-period / Year comparison with Top-N region filter
        if u.analytical_intent == "comparison" and "region" in u.dimensions and u.limit and "order_year" in available_cols:
            top_n = u.limit
            sql = (
                f"WITH top_regions AS ("
                f"SELECT region FROM {primary_table} GROUP BY region ORDER BY SUM(sales) DESC LIMIT {top_n}"
                f") "
                f"SELECT {primary_table}.region AS region, {primary_table}.order_year AS order_year, "
                f"ROUND(SUM({primary_table}.sales), 2) AS total_sales, "
                f"ROUND(SUM({primary_table}.profit), 2) AS total_profit "
                f"FROM {primary_table} "
                f"INNER JOIN top_regions ON {primary_table}.region = top_regions.region "
                f"GROUP BY {primary_table}.region, {primary_table}.order_year "
                f"ORDER BY {primary_table}.region ASC, {primary_table}.order_year ASC "
                f"LIMIT {top_n * 2}"
            )
            return TextToSQLOutput(
                sql=sql,
                expected_columns=["region", "order_year", "total_sales", "total_profit"],
                target_tables=[primary_table],
                explanation=(
                    f"Identifies the top {top_n} regions by total revenue using a CTE (`top_regions`) "
                    f"and compares their annual sales and profit across years."
                ),
                analytical_intent=u.analytical_intent,
                generation_method="deterministic_compiler",
            )

        # 5. Trend + Top-N dimension
        if u.time_dimension and u.time_dimension in available_cols and u.dimensions and u.limit:
            dim_col = u.dimensions[0] if u.dimensions[0] in available_cols else "region"
            time_col = u.time_dimension
            top_n = u.limit
            sql = (
                f"WITH ranked_dim AS ("
                f"SELECT {dim_col} FROM {primary_table} GROUP BY {dim_col} ORDER BY SUM(sales) DESC LIMIT {top_n}"
                f") "
                f"SELECT {primary_table}.{time_col} AS {time_col}, {primary_table}.{dim_col} AS {dim_col}, "
                f"ROUND(SUM({primary_table}.sales), 2) AS total_sales, "
                f"ROUND(SUM({primary_table}.profit), 2) AS total_profit "
                f"FROM {primary_table} "
                f"INNER JOIN ranked_dim ON {primary_table}.{dim_col} = ranked_dim.{dim_col} "
                f"GROUP BY {primary_table}.{time_col}, {primary_table}.{dim_col} "
                f"ORDER BY {primary_table}.{time_col} ASC, total_sales DESC "
                f"LIMIT 300"
            )
            return TextToSQLOutput(
                sql=sql,
                expected_columns=[time_col, dim_col, "total_sales", "total_profit"],
                target_tables=[primary_table],
                explanation=(
                    f"Filters for the top {top_n} `{dim_col}` values by total sales using a CTE and "
                    f"computes `{time_col}` revenue and profit trends."
                ),
                analytical_intent=u.analytical_intent,
                generation_method="deterministic_compiler",
            )

        # 6. Build standard SELECT / WHERE / GROUP BY / ORDER BY
        select_parts: List[str] = []
        group_parts: List[str] = []
        expected_cols: List[str] = []

        if u.time_dimension and u.time_dimension in available_cols:
            select_parts.append(f"{u.time_dimension}")
            group_parts.append(f"{u.time_dimension}")
            expected_cols.append(u.time_dimension)

        for dim in u.dimensions:
            if dim in available_cols and dim not in group_parts:
                select_parts.append(f"{dim}")
                group_parts.append(f"{dim}")
                expected_cols.append(dim)

        order_metric_alias = None
        for m in u.metrics:
            if m not in available_cols:
                continue
            if m == "profit_margin_pct":
                alias = "avg_profit_margin_pct"
                select_parts.append(f"ROUND(AVG(profit_margin_pct), 2) AS {alias}")
            elif m == "discount":
                alias = "avg_discount"
                select_parts.append(f"ROUND(AVG(discount), 3) AS {alias}")
            elif m == "order_id":
                alias = "order_count"
                select_parts.append(f"COUNT(DISTINCT order_id) AS {alias}")
            else:
                alias = f"total_{m}"
                select_parts.append(f"ROUND(SUM({m}), 2) AS {alias}")
            expected_cols.append(alias)
            if order_metric_alias is None:
                order_metric_alias = alias

        if "sales" in u.metrics and "profit" in available_cols and "total_profit" not in expected_cols:
            select_parts.append("ROUND(SUM(profit), 2) AS total_profit")
            expected_cols.append("total_profit")
        if "order_id" in available_cols and "order_count" not in expected_cols:
            select_parts.append("COUNT(DISTINCT order_id) AS order_count")
            expected_cols.append("order_count")

        if not select_parts:
            num_cols = [c.name for c in t_schema.columns if c.semantic_role == "numerical"]
            cat_cols = [c.name for c in t_schema.columns if c.semantic_role == "categorical"]
            if cat_cols:
                select_parts.append(cat_cols[0])
                group_parts.append(cat_cols[0])
                expected_cols.append(cat_cols[0])
            if num_cols:
                alias = f"total_{num_cols[0]}"
                select_parts.append(f"ROUND(SUM({num_cols[0]}), 2) AS {alias}")
                expected_cols.append(alias)
                order_metric_alias = alias
            else:
                select_parts.append("COUNT(*) AS row_count")
                expected_cols.append("row_count")
                order_metric_alias = "row_count"

        where_clauses = self._build_where_clauses(u, table_alias="", allowed_cols=available_cols)
        where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        group_sql = f" GROUP BY {', '.join(group_parts)}" if group_parts else ""

        if u.time_dimension and u.time_dimension in group_parts:
            order_sql = f" ORDER BY {u.time_dimension} ASC"
            if order_metric_alias and len(group_parts) > 1:
                order_sql += f", {order_metric_alias} {u.sort_order}"
        elif order_metric_alias and group_parts:
            order_sql = f" ORDER BY {order_metric_alias} {u.sort_order}"
        else:
            order_sql = ""

        limit_val = u.limit or 100
        sql = f"SELECT {', '.join(select_parts)} FROM {primary_table}{where_sql}{group_sql}{order_sql} LIMIT {limit_val}"

        explanation = (
            f"Queries `{primary_table}` to calculate {', '.join(expected_cols)}"
            + (f" grouped by {', '.join(group_parts)}" if group_parts else " across the entire dataset")
            + (f" filtered by {' AND '.join(where_clauses)}" if where_clauses else "")
            + "."
        )

        return TextToSQLOutput(
            sql=sql,
            parameters={},
            expected_columns=expected_cols,
            target_tables=[primary_table],
            explanation=explanation,
            analytical_intent=u.analytical_intent,
            generation_method="deterministic_compiler",
        )

    @staticmethod
    def _build_where_clauses(
        u: QueryUnderstandingOutput,
        table_alias: str,
        allowed_cols: set[str],
    ) -> List[str]:
        prefix = f"{table_alias}." if table_alias else ""
        clauses: List[str] = []
        for f in u.filters:
            if f.column not in allowed_cols:
                continue
            if isinstance(f.value, (int, float)):
                clauses.append(f"{prefix}{f.column} {f.operator} {f.value}")
            else:
                safe_val = str(f.value).replace("'", "''")
                clauses.append(f"{prefix}{f.column} {f.operator} '{safe_val}'")

        if u.date_range_start and u.date_range_end and "order_date" in allowed_cols:
            s_val = u.date_range_start.replace("'", "")
            e_val = u.date_range_end.replace("'", "")
            clauses.append(f"{prefix}order_date BETWEEN '{s_val}' AND '{e_val}'")

        return clauses


text_to_sql_agent = TextToSQLAgent()
