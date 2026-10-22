"""Agent 6: Data Analysis and Insights Agent — computes verified statistics, anomalies, correlations, and insights."""
import math
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from app.models.schemas import (
    DataAnalysisOutput,
    InsightItem,
    KeyMetricCard,
    QueryExecutionOutput,
    QueryUnderstandingOutput,
)


def format_metric_value(col_name: str, val: float) -> str:
    low = col_name.lower()
    if any(k in low for k in ("sales", "revenue", "profit", "spend", "cost", "price")) and "pct" not in low and "margin" not in low:
        return f"${val:,.2f}"
    if any(k in low for k in ("pct", "margin", "discount", "rate")):
        if abs(val) <= 1.0 and "discount" in low:
            return f"{val * 100:.1f}%"
        return f"{val:.2f}%"
    if float(val).is_integer():
        return f"{int(val):,}"
    return f"{val:,.2f}"


class DataAnalysisAgent:
    """Analyzes executed query results to produce grounded KPIs, comparisons, correlations, and anomalies."""

    def analyze(
        self,
        execution: QueryExecutionOutput,
        understanding: QueryUnderstandingOutput,
    ) -> DataAnalysisOutput:
        if execution.status != "success" or not execution.rows:
            return DataAnalysisOutput(
                uncertainty_notes=["Query returned zero rows; no statistical insights could be computed."]
            )

        df = pd.DataFrame(execution.rows)
        numeric_cols = [
            c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not c.lower().endswith("_year")
        ]
        dimension_cols = [c for c in df.columns if c not in numeric_cols]

        summary_stats: Dict[str, Any] = {}
        key_metrics: List[KeyMetricCard] = []
        insights: List[InsightItem] = []
        anomalies: List[str] = []
        correlations: Dict[str, float] = {}
        period_comparison: Optional[Dict[str, Any]] = None
        uncertainty_notes: List[str] = []

        # Single-row aggregate summary
        if len(df) == 1:
            row = df.iloc[0]
            for col in numeric_cols:
                val = float(row[col])
                formatted = format_metric_value(col, val)
                summary_stats[col] = {"total": val, "mean": val, "min": val, "max": val}
                label = col.replace("_", " ").title()
                key_metrics.append(
                    KeyMetricCard(label=label, value=formatted, numeric_value=val, trend="neutral")
                )
            if key_metrics:
                top_kpi = key_metrics[0]
                insights.append(
                    InsightItem(
                        title=f"Overall {top_kpi.label}",
                        description=f"Across the queried dataset, {top_kpi.label} is {top_kpi.value}.",
                        supporting_metric=f"{top_kpi.label}: {top_kpi.value}",
                        severity="positive",
                    )
                )
            return DataAnalysisOutput(
                summary_statistics=summary_stats,
                key_metrics=key_metrics,
                insights=insights,
                anomalies=anomalies,
                correlations=correlations,
                uncertainty_notes=uncertainty_notes,
            )

        # Multi-row analysis
        primary_num = numeric_cols[0] if numeric_cols else None
        primary_dim = dimension_cols[0] if dimension_cols else None

        for col in numeric_cols[:4]:
            series = pd.to_numeric(df[col], errors="coerce").dropna()
            if series.empty:
                continue
            is_rate = any(k in col.lower() for k in ("pct", "margin", "discount", "avg"))
            agg_val = float(series.mean()) if is_rate else float(series.sum())
            mean_val = float(series.mean())
            min_val = float(series.min())
            max_val = float(series.max())
            std_val = float(series.std(ddof=0)) if len(series) > 1 else 0.0

            summary_stats[col] = {
                "sum": round(float(series.sum()), 2),
                "mean": round(mean_val, 2),
                "min": round(min_val, 2),
                "max": round(max_val, 2),
                "std": round(std_val, 2),
            }
            card_label = (f"Average {col}" if is_rate else f"Cumulative {col}").replace("total_", "").replace("avg_", "").replace("_", " ").title()
            key_metrics.append(
                KeyMetricCard(
                    label=card_label,
                    value=format_metric_value(col, agg_val),
                    numeric_value=round(agg_val, 2),
                    delta=f"Avg per group: {format_metric_value(col, mean_val)}",
                    trend="up" if agg_val > 0 else "neutral",
                )
            )

        if primary_num and primary_dim:
            series = pd.to_numeric(df[primary_num], errors="coerce")
            valid_df = df.assign(_val=series).dropna(subset=["_val"])
            if not valid_df.empty:
                max_row = valid_df.loc[valid_df["_val"].idxmax()]
                min_row = valid_df.loc[valid_df["_val"].idxmin()]
                total_sum = float(valid_df["_val"].sum())

                top_name = str(max_row[primary_dim])
                top_val = float(max_row["_val"])
                top_fmt = format_metric_value(primary_num, top_val)
                share_pct = round((top_val / total_sum) * 100.0, 1) if total_sum > 0 else 0.0

                bottom_name = str(min_row[primary_dim])
                bottom_val = float(min_row["_val"])
                bottom_fmt = format_metric_value(primary_num, bottom_val)

                insights.append(
                    InsightItem(
                        title=f"Top Performer: {top_name}",
                        description=(
                            f"{top_name} leads in {primary_num.replace('_', ' ')} with {top_fmt}"
                            + (f" ({share_pct}% of total {format_metric_value(primary_num, total_sum)})." if total_sum > 0 and "pct" not in primary_num else ".")
                        ),
                        supporting_metric=f"{top_name}: {top_fmt}",
                        severity="positive",
                    )
                )

                if len(valid_df) > 1 and top_name != bottom_name:
                    insights.append(
                        InsightItem(
                            title=f"Lowest Performer: {bottom_name}",
                            description=(
                                f"{bottom_name} recorded the lowest {primary_num.replace('_', ' ')} at {bottom_fmt}, "
                                f"trailing {top_name} by {format_metric_value(primary_num, top_val - bottom_val)}."
                            ),
                            supporting_metric=f"{bottom_name}: {bottom_fmt}",
                            severity="warning" if bottom_val < 0 or (total_sum > 0 and bottom_val / total_sum < 0.15) else "info",
                        )
                    )

                # Period-over-period growth if ordered by time dimension
                if understanding.time_dimension and understanding.time_dimension in valid_df.columns and len(valid_df) >= 2:
                    t_col = understanding.time_dimension
                    time_grouped = valid_df.groupby(t_col)["_val"].sum().sort_index()
                    if len(time_grouped) >= 2:
                        first_p, first_v = str(time_grouped.index[0]), float(time_grouped.iloc[0])
                        last_p, last_v = str(time_grouped.index[-1]), float(time_grouped.iloc[-1])
                        prev_p, prev_v = str(time_grouped.index[-2]), float(time_grouped.iloc[-2])
                        pop_change_pct = round(((last_v - prev_v) / abs(prev_v)) * 100.0, 2) if prev_v != 0 else 0.0
                        overall_change_pct = round(((last_v - first_v) / abs(first_v)) * 100.0, 2) if first_v != 0 else 0.0

                        period_comparison = {
                            "latest_period": last_p,
                            "latest_value": round(last_v, 2),
                            "previous_period": prev_p,
                            "previous_value": round(prev_v, 2),
                            "period_over_period_pct": pop_change_pct,
                            "overall_change_pct": overall_change_pct,
                        }
                        direction = "increased" if pop_change_pct >= 0 else "decreased"
                        insights.append(
                            InsightItem(
                                title=f"Period-over-Period Change ({prev_p} to {last_p})",
                                description=(
                                    f"{primary_num.replace('_', ' ').title()} {direction} by {abs(pop_change_pct):.2f}% "
                                    f"from {format_metric_value(primary_num, prev_v)} in {prev_p} to "
                                    f"{format_metric_value(primary_num, last_v)} in {last_p}."
                                ),
                                supporting_metric=f"{pop_change_pct:+.2f}% ({prev_p} vs {last_p})",
                                severity="positive" if pop_change_pct >= 0 else "warning",
                            )
                        )

                # Z-score anomaly detection across rows
                if len(valid_df) >= 4:
                    mean_v = float(valid_df["_val"].mean())
                    std_v = float(valid_df["_val"].std(ddof=0))
                    if std_v > 0:
                        for _, r in valid_df.iterrows():
                            z = (float(r["_val"]) - mean_v) / std_v
                            if abs(z) >= 1.85:
                                label_str = str(r[primary_dim])
                                val_str = format_metric_value(primary_num, float(r["_val"]))
                                kind = "high spike" if z > 0 else "sharp drop"
                                msg = f"Statistical {kind} in {label_str}: {val_str} (z-score = {z:+.2f} vs mean {format_metric_value(primary_num, mean_v)})."
                                anomalies.append(msg)

        # Correlation analysis when 2+ numeric columns exist
        if len(numeric_cols) >= 2 and len(df) >= 3:
            c1, c2 = numeric_cols[0], numeric_cols[1]
            s1 = pd.to_numeric(df[c1], errors="coerce")
            s2 = pd.to_numeric(df[c2], errors="coerce")
            valid_pair = pd.DataFrame({"a": s1, "b": s2}).dropna()
            if len(valid_pair) >= 3 and valid_pair["a"].std() > 0 and valid_pair["b"].std() > 0:
                r_val = float(valid_pair["a"].corr(valid_pair["b"]))
                if not math.isnan(r_val):
                    pair_key = f"{c1}_vs_{c2}"
                    correlations[pair_key] = round(r_val, 3)
                    if understanding.analytical_intent == "correlation" or abs(r_val) >= 0.6:
                        strength = "strong" if abs(r_val) >= 0.7 else ("moderate" if abs(r_val) >= 0.4 else "weak")
                        sign_word = "positive" if r_val >= 0 else "negative"
                        insights.append(
                            InsightItem(
                                title=f"Observed {strength.title()} Correlation ({c1} vs {c2})",
                                description=(
                                    f"Pearson correlation between {c1.replace('_', ' ')} and {c2.replace('_', ' ')} is "
                                    f"r = {r_val:.3f} ({strength} {sign_word} association across {len(valid_pair)} observations). "
                                    "Note: observed correlation does not establish direct causality."
                                ),
                                supporting_metric=f"r = {r_val:.3f}",
                                severity="info",
                            )
                        )

        if len(df) < 5:
            uncertainty_notes.append(
                f"Sample size in aggregated result is small ({len(df)} groups); interpret statistical variance cautiously."
            )

        return DataAnalysisOutput(
            summary_statistics=summary_stats,
            key_metrics=key_metrics,
            insights=insights,
            anomalies=anomalies,
            correlations=correlations,
            period_comparison=period_comparison,
            uncertainty_notes=uncertainty_notes,
        )


data_analysis_agent = DataAnalysisAgent()
