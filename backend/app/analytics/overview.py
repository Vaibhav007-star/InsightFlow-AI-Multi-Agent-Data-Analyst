"""Live Executive BI Overview & Table Preview generator for any active SQLite dataset."""
from typing import Any, Dict, List, Optional
import sqlite3
import pandas as pd

from app.database.manager import db_manager


def _pick_primary_table(conn: sqlite3.Connection) -> str:
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [r[0] for r in cur.fetchall()]
    for preferred in ("superstore_sales", "superstore_orders", "orders", "aapl_market_data", "global_indicators"):
        if preferred in tables:
            return preferred
    return tables[0]


def _format_currency(val: float) -> str:
    if abs(val) >= 1_000_000:
        return f"${val / 1_000_000:,.2f}M"
    if abs(val) >= 1_000:
        return f"${val:,.2f}"
    return f"${val:,.2f}"


def get_dataset_preview(dataset_id: str, limit: int = 12) -> Dict[str, Any]:
    """Return sample rows for every table in the active dataset."""
    conn = db_manager.get_readonly_connection(dataset_id)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = [r[0] for r in cur.fetchall()]
        previews: Dict[str, Any] = {}
        for tbl in tables:
            df = pd.read_sql_query(f'SELECT * FROM "{tbl}" LIMIT {int(limit)}', conn)
            previews[tbl] = {
                "columns": list(df.columns),
                "rows": df.fillna("").to_dict(orient="records"),
            }
        return {"dataset_id": dataset_id, "tables": previews}
    finally:
        conn.close()


def build_dataset_overview(dataset_id: str) -> Dict[str, Any]:
    """Compute real SQL-backed Executive KPIs, trends, breakdowns, and top/bottom performers."""
    conn = db_manager.get_readonly_connection(dataset_id)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = [r[0] for r in cur.fetchall()]
        primary_table = _pick_primary_table(conn)

        cols_info = cur.execute(f'PRAGMA table_info("{primary_table}")').fetchall()
        cols = [r[1] for r in cols_info]
        col_set = set(cols)

        # Case 1: Superstore-style retail dataset (kaggle_superstore or real_us_superstore)
        if {"sales", "profit"}.issubset(col_set):
            return _build_superstore_overview(conn, dataset_id, primary_table, tables, col_set)

        # Case 2: Generic real dataset (e.g. AAPL financials, Gapminder, or user-uploaded CSV/XLSX)
        return _build_generic_overview(conn, dataset_id, primary_table)
    finally:
        conn.close()


def _build_superstore_overview(
    conn: sqlite3.Connection,
    dataset_id: str,
    table: str,
    tables: List[str],
    col_set: set,
) -> Dict[str, Any]:
    df_kpi = pd.read_sql_query(
        f"""
        SELECT
            ROUND(SUM(sales), 2) AS total_revenue,
            ROUND(SUM(profit), 2) AS total_profit,
            COUNT(DISTINCT order_id) AS total_orders,
            COUNT(*) AS total_line_items,
            ROUND(AVG(sales), 2) AS avg_order_value,
            ROUND(AVG(discount) * 100, 1) AS avg_discount_pct,
            COUNT(DISTINCT customer_id) AS unique_customers
        FROM "{table}"
        """,
        conn,
    ).iloc[0]

    total_rev = float(df_kpi["total_revenue"] or 0)
    total_profit = float(df_kpi["total_profit"] or 0)
    margin_pct = round((total_profit / total_rev) * 100, 1) if total_rev else 0.0

    kpis = [
        {"label": "Total Revenue", "value": _format_currency(total_rev), "sub": f"{int(df_kpi['total_line_items']):,} transactions", "tone": "indigo"},
        {"label": "Net Profit", "value": _format_currency(total_profit), "sub": f"{margin_pct}% gross margin", "tone": "emerald"},
        {"label": "Total Orders", "value": f"{int(df_kpi['total_orders']):,}", "sub": f"{int(df_kpi['unique_customers']):,} unique customers", "tone": "sky"},
        {"label": "Avg Line Value", "value": _format_currency(float(df_kpi["avg_order_value"] or 0)), "sub": f"Avg discount {df_kpi['avg_discount_pct']}%", "tone": "amber"},
    ]

    time_col = "order_month" if "order_month" in col_set else ("order_date" if "order_date" in col_set else None)
    monthly_trend: List[Dict[str, Any]] = []
    if time_col:
        df_trend = pd.read_sql_query(
            f"""
            SELECT {time_col} AS period,
                   ROUND(SUM(sales), 2) AS sales,
                   ROUND(SUM(profit), 2) AS profit,
                   COUNT(*) AS orders
            FROM "{table}"
            WHERE {time_col} IS NOT NULL
            GROUP BY {time_col}
            ORDER BY {time_col} ASC
            """,
            conn,
        )
        monthly_trend = df_trend.to_dict(orient="records")

    regional_breakdown: List[Dict[str, Any]] = []
    if "region" in col_set:
        df_reg = pd.read_sql_query(
            f"""
            SELECT region,
                   ROUND(SUM(sales), 2) AS sales,
                   ROUND(SUM(profit), 2) AS profit,
                   ROUND((SUM(profit) / NULLIF(SUM(sales), 0)) * 100, 1) AS margin_pct
            FROM "{table}"
            GROUP BY region
            ORDER BY sales DESC
            """,
            conn,
        )
        regional_breakdown = df_reg.to_dict(orient="records")

    category_breakdown: List[Dict[str, Any]] = []
    if "category" in col_set:
        df_cat = pd.read_sql_query(
            f"""
            SELECT category,
                   ROUND(SUM(sales), 2) AS sales,
                   ROUND(SUM(profit), 2) AS profit
            FROM "{table}"
            GROUP BY category
            ORDER BY sales DESC
            """,
            conn,
        )
        category_breakdown = df_cat.to_dict(orient="records")

    subcat_breakdown: List[Dict[str, Any]] = []
    if "sub_category" in col_set:
        df_sub = pd.read_sql_query(
            f"""
            SELECT sub_category,
                   ROUND(SUM(sales), 2) AS sales,
                   ROUND(SUM(profit), 2) AS profit
            FROM "{table}"
            GROUP BY sub_category
            ORDER BY sales DESC
            LIMIT 10
            """,
            conn,
        )
        subcat_breakdown = df_sub.to_dict(orient="records")

    top_products: List[Dict[str, Any]] = []
    if "product_name" in col_set:
        df_top = pd.read_sql_query(
            f"""
            SELECT product_name,
                   ROUND(SUM(sales), 2) AS sales,
                   ROUND(SUM(profit), 2) AS profit,
                   ROUND((SUM(profit) / NULLIF(SUM(sales), 0)) * 100, 1) AS margin_pct
            FROM "{table}"
            GROUP BY product_name
            ORDER BY sales DESC
            LIMIT 8
            """,
            conn,
        )
        top_products = df_top.to_dict(orient="records")

    marketing_roas: List[Dict[str, Any]] = []
    if "regional_marketing" in tables:
        df_mkt = pd.read_sql_query(
            """
            SELECT region,
                   ROUND(SUM(ad_spend), 2) AS ad_spend,
                   ROUND(SUM(attributed_revenue), 2) AS attributed_revenue,
                   ROUND(SUM(attributed_revenue) / NULLIF(SUM(ad_spend), 0), 2) AS roas
            FROM regional_marketing
            GROUP BY region
            ORDER BY attributed_revenue DESC
            """,
            conn,
        )
        marketing_roas = df_mkt.to_dict(orient="records")

    return {
        "dataset_id": dataset_id,
        "profile": "retail",
        "kpis": kpis,
        "time_trend": monthly_trend,
        "time_key": "period",
        "time_series": [
            {"data_key": "sales", "name": "Revenue ($)", "color": "#4f46e5"},
            {"data_key": "profit", "name": "Net Profit ($)", "color": "#10b981"},
        ],
        "regional_breakdown": regional_breakdown,
        "category_breakdown": category_breakdown,
        "subcat_breakdown": subcat_breakdown,
        "top_performers": top_products,
        "marketing_roas": marketing_roas,
    }


def _build_generic_overview(
    conn: sqlite3.Connection,
    dataset_id: str,
    table: str,
) -> Dict[str, Any]:
    df = pd.read_sql_query(f'SELECT * FROM "{table}"', conn)
    numeric_cols = [
        c for c in df.columns
        if pd.api.types.is_numeric_dtype(df[c]) and not c.lower().endswith(("id", "code", "year"))
    ]
    time_candidates = [c for c in df.columns if any(k in c.lower() for k in ("month", "date", "year", "period", "time"))]
    dim_candidates = [
        c for c in df.columns
        if c not in numeric_cols and c not in time_candidates and df[c].nunique() <= 50
    ]

    primary_num = numeric_cols[0] if numeric_cols else None
    secondary_num = numeric_cols[1] if len(numeric_cols) > 1 else None
    time_col = time_candidates[0] if time_candidates else None
    dim_col = dim_candidates[0] if dim_candidates else None

    kpis = [
        {"label": "Total Records", "value": f"{len(df):,}", "sub": f"Table: {table}", "tone": "indigo"},
        {"label": "Columns Profiled", "value": f"{len(df.columns)}", "sub": f"{len(numeric_cols)} numeric metrics", "tone": "sky"},
    ]
    if primary_num:
        total_v = float(df[primary_num].sum())
        avg_v = float(df[primary_num].mean())
        is_currency = any(k in primary_num.lower() for k in ("sales", "price", "gdp", "revenue", "profit", "close", "open", "high", "low"))
        kpis.append({
            "label": f"Total {primary_num.replace('_', ' ').title()}",
            "value": _format_currency(total_v) if is_currency else f"{total_v:,.2f}",
            "sub": f"Avg: {avg_v:,.2f}",
            "tone": "emerald",
        })
    if secondary_num:
        avg_s = float(df[secondary_num].mean())
        kpis.append({
            "label": f"Avg {secondary_num.replace('_', ' ').title()}",
            "value": f"{avg_s:,.2f}",
            "sub": f"Max: {float(df[secondary_num].max()):,.2f}",
            "tone": "amber",
        })

    time_trend: List[Dict[str, Any]] = []
    time_series: List[Dict[str, str]] = []
    if time_col and primary_num:
        agg_cols = [primary_num] + ([secondary_num] if secondary_num else [])
        grouped = df.groupby(time_col, as_index=False)[agg_cols].mean(numeric_only=True).sort_values(time_col)
        for c in agg_cols:
            grouped[c] = grouped[c].round(2)
        time_trend = grouped.tail(60).to_dict(orient="records")
        time_series = [
            {"data_key": c, "name": c.replace("_", " ").title(), "color": "#4f46e5" if i == 0 else "#10b981"}
            for i, c in enumerate(agg_cols)
        ]

    category_breakdown: List[Dict[str, Any]] = []
    if dim_col and primary_num:
        cat_df = df.groupby(dim_col, as_index=False)[primary_num].sum(numeric_only=True).sort_values(primary_num, ascending=False).head(8)
        cat_df[primary_num] = cat_df[primary_num].round(2)
        cat_df = cat_df.rename(columns={dim_col: "category", primary_num: "sales"})
        category_breakdown = cat_df.to_dict(orient="records")

    top_performers = df.head(8).fillna("").to_dict(orient="records")

    return {
        "dataset_id": dataset_id,
        "profile": "generic",
        "kpis": kpis,
        "time_trend": time_trend,
        "time_key": time_col or "index",
        "time_series": time_series,
        "regional_breakdown": [],
        "category_breakdown": category_breakdown,
        "subcat_breakdown": [],
        "top_performers": top_performers,
        "marketing_roas": [],
    }
