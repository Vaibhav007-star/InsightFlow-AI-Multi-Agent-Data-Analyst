"""Agent 1: Query Understanding Agent — interprets natural-language questions, context, and schema fit."""
import re
from typing import Any, Dict, List, Optional

from app.models.schemas import FilterCondition, QueryUnderstandingOutput, SchemaDiscoveryOutput

UNANSWERABLE_DOMAIN_KEYWORDS = {
    "weather", "temperature", "rainfall", "stock price", "bitcoin", "ethereum", "cryptocurrency",
    "employee salary", "hr turnover", "churn rate", "hospital", "patient", "blood pressure",
    "flight delay", "carbon_footprint", "carbon emissions", "server cpu", "memory usage",
}

METRIC_SYNONYMS = {
    "revenue": "sales",
    "sales": "sales",
    "total sales": "sales",
    "turnover": "sales",
    "profit": "profit",
    "earnings": "profit",
    "net income": "profit",
    "margin": "profit_margin_pct",
    "profit margin": "profit_margin_pct",
    "profit margins": "profit_margin_pct",
    "quantity": "quantity",
    "units": "quantity",
    "volume": "quantity",
    "discount": "discount",
    "discounts": "discount",
    "ad spend": "ad_spend",
    "advertising spend": "ad_spend",
    "marketing spend": "ad_spend",
    "impressions": "impressions",
    "orders": "order_id",
    "order count": "order_id",
}

DIMENSION_SYNONYMS = {
    "region": "region",
    "regions": "region",
    "category": "category",
    "categories": "category",
    "sub-category": "sub_category",
    "sub_category": "sub_category",
    "subcategory": "sub_category",
    "subcategories": "sub_category",
    "product": "product_name",
    "products": "product_name",
    "segment": "segment",
    "segments": "segment",
    "customer segment": "segment",
    "customer segments": "segment",
    "customer": "customer_name",
    "customers": "customer_name",
    "state": "state",
    "states": "state",
    "city": "city",
    "cities": "city",
    "ship mode": "ship_mode",
    "shipping mode": "ship_mode",
    "month": "order_month",
    "monthly": "order_month",
    "quarter": "order_quarter",
    "quarterly": "order_quarter",
    "year": "order_year",
    "yearly": "order_year",
    "annual": "order_year",
    "daily": "order_date",
    "day": "order_date",
}


class QueryUnderstandingAgent:
    """Interprets plain-English analytical questions, resolves follow-up context, and checks schema grounding."""

    def understand(
        self,
        question: str,
        schema: SchemaDiscoveryOutput,
        conversation_context: Optional[Dict[str, Any]] = None,
    ) -> QueryUnderstandingOutput:
        raw_q = question.strip()
        q_lower = raw_q.lower()
        q_upper = raw_q.upper()

        # Check if raw input is a direct SQL probe or destructive/injection attempt -> let SQL Security Agent handle it
        is_direct_sql_probe = (
            any(
                q_upper.startswith(prefix)
                for prefix in ("SELECT ", "WITH ", "DROP ", "DELETE ", "UPDATE ", "INSERT ", "ALTER ", "CREATE ", "ATTACH ", "PRAGMA ", "TRUNCATE ")
            )
            or ";" in raw_q
            or "/*" in raw_q
            or "--" in raw_q
            or "OR 1=1" in q_upper
            or "SQLITE_MASTER" in q_upper
        )

        available_cols = {
            c.name.lower()
            for t in schema.tables
            for c in t.columns
        }
        numerical_cols = [
            c.name
            for t in schema.tables
            for c in t.columns
            if c.semantic_role == "numerical"
        ]
        categorical_cols = [
            c.name
            for t in schema.tables
            for c in t.columns
            if c.semantic_role == "categorical"
        ]

        total_rows = sum(t.row_count for t in schema.tables)
        if total_rows == 0 and not is_direct_sql_probe:
            return QueryUnderstandingOutput(
                original_question=raw_q,
                normalized_question=q_lower,
                analytical_intent="unanswerable",
                unanswerable_reason="The selected dataset is empty (contains 0 rows).",
            )

        if not is_direct_sql_probe:
            # 1. Check if the user is explicitly referencing a non-existent column (e.g. "column foo_bar")
            explicit_col_match = re.findall(r"\bcolumn\s+['\"]?([a-zA-Z_][a-zA-Z0-9_]*)['\"]?", q_lower)
            unknown_cols = [c for c in explicit_col_match if c not in available_cols]
            if unknown_cols:
                return QueryUnderstandingOutput(
                    original_question=raw_q,
                    normalized_question=q_lower,
                    analytical_intent="unanswerable",
                    referenced_unknown_columns=unknown_cols,
                    unanswerable_reason=(
                        f"Column(s) {unknown_cols} do not exist in dataset '{schema.dataset_id}'. "
                        f"Available columns: {sorted(available_cols)}."
                    ),
                )

            # 2. Check for completely out-of-domain / unanswerable questions
            for kw in UNANSWERABLE_DOMAIN_KEYWORDS:
                if kw in q_lower and kw.replace(" ", "_") not in available_cols:
                    return QueryUnderstandingOutput(
                        original_question=raw_q,
                        normalized_question=q_lower,
                        analytical_intent="unanswerable",
                        unanswerable_reason=(
                            f"The dataset '{schema.dataset_name}' does not contain data regarding '{kw}'. "
                            f"Available tables are {[t.table_name for t in schema.tables]}."
                        ),
                    )

        # 3. Check if question is overly vague/ambiguous
        if q_lower in {"analyze", "show me", "what happened", "tell me something", "help"}:
            return QueryUnderstandingOutput(
                original_question=raw_q,
                normalized_question=q_lower,
                analytical_intent="ambiguous",
                needs_clarification=True,
                clarification_question=(
                    "Could you clarify which metric (e.g., Sales, Profit, Profit Margin, Quantity) and breakdown "
                    "(e.g., by Region, Category, Customer Segment, or Month) you would like to analyze?"
                ),
            )

        # 4. Detect follow-up references
        is_follow_up = False
        prev_metrics: List[str] = []
        prev_dimensions: List[str] = []
        prev_filters: List[FilterCondition] = []
        prev_time_dim: Optional[str] = None
        prev_time_grain: Optional[str] = None

        follow_up_cues = (
            "now show", "only the", "those ", "that ", "instead", "what about",
            "filter by", "for only", "break that down", "same for", "compare those",
            "previous year", "top three", "top 3", "top five", "top 5",
        )
        if conversation_context and conversation_context.get("last_understanding") and not is_direct_sql_probe:
            last_u: QueryUnderstandingOutput = conversation_context["last_understanding"]
            if any(q_lower.startswith(w) for w in ("now ", "and ", "also ", "only ", "compare those", "what about")) or any(
                cue in q_lower for cue in follow_up_cues
            ):
                is_follow_up = True
                prev_metrics = list(last_u.metrics)
                prev_dimensions = list(last_u.dimensions)
                prev_filters = list(last_u.filters)
                prev_time_dim = last_u.time_dimension
                prev_time_grain = last_u.time_grain

        # 5. Extract metrics
        metrics: List[str] = []
        for phrase, col_target in sorted(METRIC_SYNONYMS.items(), key=lambda x: -len(x[0])):
            if re.search(rf"\b{re.escape(phrase)}\b", q_lower):
                if col_target in available_cols and col_target not in metrics:
                    metrics.append(col_target)

        for col in numerical_cols:
            if re.search(rf"\b{re.escape(col.lower())}\b", q_lower) and col not in metrics:
                metrics.append(col)

        if not metrics and is_follow_up and prev_metrics:
            metrics = prev_metrics
        if not metrics:
            if "sales" in available_cols:
                metrics = ["sales"]
                if "profit" in available_cols and ("declin" in q_lower or "underperform" in q_lower or "summary" in q_lower or "summarize" in q_lower):
                    metrics.append("profit")
            elif numerical_cols:
                metrics = [numerical_cols[0]]

        # 6. Extract dimensions & time grain
        dimensions: List[str] = []
        time_dimension: Optional[str] = None
        time_grain: Optional[str] = None

        if any(w in q_lower for w in ("monthly", "by month", "each month", "previous 12 months", "last 12 months", "over time", "trend")):
            if "order_month" in available_cols:
                time_dimension = "order_month"
                time_grain = "month"
            elif "month" in available_cols:
                time_dimension = "month"
                time_grain = "month"
        elif any(w in q_lower for w in ("quarterly", "by quarter", "quarter", "last quarter", "previous quarter")):
            if "order_quarter" in available_cols:
                time_dimension = "order_quarter"
                time_grain = "quarter"
        elif any(w in q_lower for w in ("daily", "by day", "daily sales")):
            if "order_date" in available_cols:
                time_dimension = "order_date"
                time_grain = "day"
        elif any(w in q_lower for w in ("yearly", "by year", "annual", "previous year", "last year")):
            if "order_year" in available_cols:
                time_dimension = "order_year"
                time_grain = "year"

        for phrase, dim_col in sorted(DIMENSION_SYNONYMS.items(), key=lambda x: -len(x[0])):
            if re.search(rf"\b{re.escape(phrase)}\b", q_lower):
                if dim_col in available_cols:
                    if dim_col in {"order_month", "order_quarter", "order_year", "order_date"}:
                        if not time_dimension:
                            time_dimension = dim_col
                    elif dim_col not in dimensions:
                        dimensions.append(dim_col)

        for col in categorical_cols:
            if re.search(rf"\b{re.escape(col.lower())}\b", q_lower) and col not in dimensions:
                dimensions.append(col)

        if is_follow_up:
            if not dimensions and prev_dimensions:
                dimensions = prev_dimensions
            if not time_dimension and prev_time_dim:
                time_dimension = prev_time_dim
                time_grain = prev_time_grain

        # 7. Extract Top-N / Limit
        limit: Optional[int] = None
        word_to_num = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10}
        top_match = re.search(r"\b(?:top|bottom|first|highest|lowest)\s+(\d+|one|two|three|four|five|ten)\b", q_lower)
        if top_match:
            val_str = top_match.group(1)
            limit = int(val_str) if val_str.isdigit() else word_to_num.get(val_str, 5)

        # 8. Extract Filters
        filters: List[FilterCondition] = []
        if is_follow_up and prev_filters:
            filters = list(prev_filters)

        for reg in ("West", "East", "Central", "South"):
            if re.search(rf"\b{reg.lower()}\b", q_lower) and "region" in available_cols:
                filters = [f for f in filters if f.column != "region"]
                filters.append(FilterCondition(column="region", operator="=", value=reg))

        for cat in ("Technology", "Furniture", "Office Supplies"):
            if re.search(rf"\b{cat.lower()}\b", q_lower) and "category" in available_cols:
                filters = [f for f in filters if f.column != "category"]
                filters.append(FilterCondition(column="category", operator="=", value=cat))

        for seg in ("Consumer", "Corporate", "Home Office"):
            if re.search(rf"\b{seg.lower()}\b", q_lower) and "segment" in available_cols:
                filters = [f for f in filters if f.column != "segment"]
                filters.append(FilterCondition(column="segment", operator="=", value=seg))

        date_matches = re.findall(r"\b(202[0-9]-\d{2}-\d{2})\b", q_lower)
        date_range_start: Optional[str] = None
        date_range_end: Optional[str] = None
        if len(date_matches) >= 2:
            date_range_start, date_range_end = sorted(date_matches[:2])
        elif "2025" in q_lower and "2024" not in q_lower and "compare" not in q_lower:
            if "order_year" in available_cols:
                filters = [f for f in filters if f.column != "order_year"]
                filters.append(FilterCondition(column="order_year", operator="=", value=2025))
        elif "2024" in q_lower and "2025" not in q_lower and "compare" not in q_lower:
            if "order_year" in available_cols:
                filters = [f for f in filters if f.column != "order_year"]
                filters.append(FilterCondition(column="order_year", operator="=", value=2024))

        requires_join = False
        table_names = {t.table_name for t in schema.tables}
        if "join" in q_lower or ("orders" in table_names and "customers" in table_names and "customer" in q_lower and "superstore_sales" not in q_lower):
            requires_join = True

        if "advertising" in q_lower or "ad spend" in q_lower or "relationship" in q_lower or "correlation" in q_lower:
            intent = "correlation"
            if "ad_spend" in available_cols and "ad_spend" not in metrics:
                metrics = ["ad_spend", "attributed_revenue"]
            if "region" in available_cols and "region" not in dimensions:
                dimensions = ["region"]
        elif any(w in q_lower for w in ("unusual", "anomal", "outlier", "spike", "drop", "declin", "why did")):
            intent = "anomaly"
            if not time_dimension and "order_quarter" in available_cols:
                time_dimension = "order_quarter"
                time_grain = "quarter"
            if not dimensions and "region" in available_cols:
                dimensions = ["region"]
        elif any(w in q_lower for w in ("compare", "comparison", "vs", "versus", "previous quarter", "last quarter", "previous year")):
            intent = "comparison"
            if not time_dimension and "order_quarter" in available_cols and "quarter" in q_lower:
                time_dimension = "order_quarter"
                time_grain = "quarter"
            elif not time_dimension and "order_year" in available_cols and "year" in q_lower:
                time_dimension = "order_year"
                time_grain = "year"
        elif time_dimension and not limit:
            intent = "trend"
        elif limit or any(w in q_lower for w in ("top", "highest", "best", "most", "underperform", "lowest", "worst", "rank")):
            intent = "ranking"
            if not dimensions:
                if "product" in q_lower and "product_name" in available_cols:
                    dimensions = ["product_name"]
                elif "region" in q_lower and "region" in available_cols:
                    dimensions = ["region"]
                elif "segment" in q_lower and "segment" in available_cols:
                    dimensions = ["segment"]
                elif "category" in available_cols:
                    dimensions = ["category"]
        elif dimensions:
            intent = "segmentation"
        else:
            intent = "summary"

        sort_order = "ASC" if any(w in q_lower for w in ("lowest", "worst", "underperform", "bottom", "least")) else "DESC"

        return QueryUnderstandingOutput(
            original_question=raw_q,
            normalized_question=q_lower,
            analytical_intent=intent,
            metrics=metrics,
            dimensions=dimensions,
            filters=filters,
            time_dimension=time_dimension,
            time_grain=time_grain,
            date_range_start=date_range_start,
            date_range_end=date_range_end,
            comparison_type="period_over_period" if intent == "comparison" else None,
            sort_by=metrics[0] if metrics else None,
            sort_order=sort_order,
            limit=limit,
            requires_join=requires_join,
            is_follow_up=is_follow_up,
        )


query_understanding_agent = QueryUnderstandingAgent()
