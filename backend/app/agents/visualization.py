"""Agent 7: Visualization Agent — selects appropriate chart encodings and builds Recharts configurations."""
from typing import Any, Dict, List
import pandas as pd

from app.models.schemas import (
    ChartSeriesConfig,
    QueryExecutionOutput,
    QueryUnderstandingOutput,
    VisualizationOutput,
)

PALETTE = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"]


class VisualizationAgent:
    """Determines optimal visualization type from query intent and actual result structure."""

    def build_visualization(
        self,
        execution: QueryExecutionOutput,
        understanding: QueryUnderstandingOutput,
    ) -> VisualizationOutput:
        if execution.status != "success" or not execution.rows:
            return VisualizationOutput(
                chart_type="table",
                title="No Data Available for Visualization",
                recommend_table_only=True,
                selection_rationale="Query returned zero rows; defaulting to empty state table.",
            )

        rows = execution.rows
        df = pd.DataFrame(rows)
        numeric_cols = [
            c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not c.lower().endswith("_year")
        ]
        dim_cols = [c for c in df.columns if c not in numeric_cols]

        # Single-row aggregate result -> table + KPI cards (chart not justified)
        if len(rows) <= 1 or not numeric_cols:
            return VisualizationOutput(
                chart_type="table",
                title=f"Summary Result: {understanding.original_question[:65]}",
                subtitle="Single aggregate record — displayed via KPI summary cards and table",
                chart_data=rows,
                recommend_table_only=True,
                selection_rationale="Single-row aggregate result does not warrant a multi-point chart.",
            )

        x_key = dim_cols[0] if dim_cols else df.columns[0]
        # If there are two dimension columns (e.g. order_month + region), pivot or combine labels cleanly
        chart_rows = rows
        if len(dim_cols) >= 2 and understanding.time_dimension in dim_cols:
            time_col = understanding.time_dimension
            group_col = [d for d in dim_cols if d != time_col][0]
            val_col = numeric_cols[0]
            try:
                pivoted = df.pivot(index=time_col, columns=group_col, values=val_col).reset_index().fillna(0)
                chart_rows = pivoted.to_dict(orient="records")
                series_list = [
                    ChartSeriesConfig(
                        data_key=str(col_name),
                        name=str(col_name),
                        color=PALETTE[idx % len(PALETTE)],
                    )
                    for idx, col_name in enumerate(pivoted.columns)
                    if col_name != time_col
                ]
                return VisualizationOutput(
                    chart_type="line",
                    title=f"{val_col.replace('_', ' ').title()} Over Time by {group_col.replace('_', ' ').title()}",
                    subtitle=f"Multi-series time trend across {len(chart_rows)} time periods",
                    x_axis_key=time_col,
                    x_axis_label=time_col.replace("_", " ").title(),
                    y_axis_label=val_col.replace("_", " ").title(),
                    series=series_list,
                    chart_data=chart_rows,
                    selection_rationale="Selected multi-series line chart to compare time-series trajectories across groups.",
                )
            except Exception:
                pass

        if len(dim_cols) >= 2:
            # Combine dimensions into a readable composite label for bar/ranking charts
            composite_rows: List[Dict[str, Any]] = []
            for r in rows:
                copy_r = dict(r)
                copy_r["_composite_label"] = " • ".join(str(r.get(d, "")) for d in dim_cols[:2])
                composite_rows.append(copy_r)
            chart_rows = composite_rows
            x_key = "_composite_label"

        # Choose chart type based on analytical intent & cardinality
        if understanding.analytical_intent == "correlation" and len(numeric_cols) >= 2:
            chart_type = "scatter"
            x_key = numeric_cols[0]
            series = [
                ChartSeriesConfig(
                    data_key=numeric_cols[1],
                    name=numeric_cols[1].replace("_", " ").title(),
                    color=PALETTE[0],
                )
            ]
            rationale = f"Selected scatter plot to inspect bivariate relationship between {numeric_cols[0]} and {numeric_cols[1]}."
        elif understanding.time_dimension and understanding.time_dimension in df.columns:
            chart_type = "line"
            x_key = understanding.time_dimension
            series = [
                ChartSeriesConfig(
                    data_key=col,
                    name=col.replace("_", " ").title(),
                    color=PALETTE[idx % len(PALETTE)],
                )
                for idx, col in enumerate(numeric_cols[:2])
            ]
            rationale = "Selected line chart to highlight continuous temporal trends and period-over-period inflection points."
        elif (
            understanding.analytical_intent == "segmentation"
            and 2 <= len(chart_rows) <= 6
            and all(float(r.get(numeric_cols[0], 0) or 0) >= 0 for r in chart_rows)
            and any(w in understanding.normalized_question for w in ("share", "proportion", "breakdown", "segment"))
        ):
            chart_type = "pie"
            series = [
                ChartSeriesConfig(
                    data_key=numeric_cols[0],
                    name=numeric_cols[0].replace("_", " ").title(),
                    color=PALETTE[0],
                )
            ]
            rationale = "Selected donut/pie chart for low-cardinality part-to-whole segment comparison."
        elif len(chart_rows) > 8:
            chart_type = "horizontal_bar"
            series = [
                ChartSeriesConfig(
                    data_key=numeric_cols[0],
                    name=numeric_cols[0].replace("_", " ").title(),
                    color=PALETTE[0],
                )
            ]
            rationale = "Selected horizontal bar chart so longer category/product labels remain legible."
        else:
            chart_type = "bar"
            series = [
                ChartSeriesConfig(
                    data_key=col,
                    name=col.replace("_", " ").title(),
                    color=PALETTE[idx % len(PALETTE)],
                )
                for idx, col in enumerate(numeric_cols[:2])
            ]
            rationale = "Selected grouped bar chart for clear categorical magnitude comparison."

        return VisualizationOutput(
            chart_type=chart_type,
            title=f"{numeric_cols[0].replace('_', ' ').title()} by {dim_cols[0].replace('_', ' ').title() if dim_cols else 'Metric'}",
            subtitle=f"Based on {len(chart_rows)} verified query result records",
            x_axis_key=x_key,
            x_axis_label=x_key.replace("_composite_label", "Group").replace("_", " ").title(),
            y_axis_label=numeric_cols[0].replace("_", " ").title(),
            series=series,
            chart_data=chart_rows[:50],
            selection_rationale=rationale,
            recommend_table_only=False,
        )


visualization_agent = VisualizationAgent()
