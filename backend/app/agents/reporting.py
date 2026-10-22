"""Agent 8: Response and Reporting Agent — synthesizes findings, recommendations, SQL explanation, and caveats."""
from typing import Any, Dict, List

from app.models.schemas import (
    AgentTraceStep,
    AnalyticalReportOutput,
    DataAnalysisOutput,
    InsightItem,
    KeyMetricCard,
    QueryExecutionOutput,
    QueryUnderstandingOutput,
    SQLValidationOutput,
    TextToSQLOutput,
    VisualizationOutput,
)


class ReportingAgent:
    """Combines all upstream agent outputs into an executive analytical report with verifiable figures."""

    def build_report(
        self,
        session_id: str,
        understanding: QueryUnderstandingOutput,
        sql_output: TextToSQLOutput,
        validation: SQLValidationOutput,
        execution: QueryExecutionOutput,
        analysis: DataAnalysisOutput,
        visualization: VisualizationOutput,
        agent_trace: List[AgentTraceStep],
        active_filters: Dict[str, Any],
        total_duration_ms: float,
        cached_hit: bool = False,
        forecast: Any = None,
        simulation: Any = None,
    ) -> AnalyticalReportOutput:
        # Handle empty result sets
        if execution.status == "empty":
            return AnalyticalReportOutput(
                session_id=session_id,
                question=understanding.original_question,
                status="success",
                direct_answer=(
                    "Your query executed safely but returned 0 matching rows. "
                    "Check whether the applied date range or category filters exclude all records."
                ),
                key_metrics=[],
                insights=[],
                anomalies=[],
                recommendations=[
                    "Broaden the date range or remove restrictive dimension filters to include active records."
                ],
                sql_query=validation.validated_sql,
                sql_explanation=sql_output.explanation,
                data_limitations=analysis.uncertainty_notes,
                confidence_level="Medium",
                visualization=visualization,
                execution=execution,
                query_understanding=understanding,
                validation=validation,
                agent_trace=agent_trace,
                active_filters=active_filters,
                cached_hit=cached_hit,
                total_duration_ms=total_duration_ms,
            )

        # Compose direct executive answer grounded in analysis.insights and analysis.key_metrics
        headline_parts: List[str] = []
        if analysis.key_metrics:
            kpi_summary = ", ".join(f"{m.label} is {m.value}" for m in analysis.key_metrics[:2])
            headline_parts.append(f"Based on the executed query ({execution.row_count} rows returned), {kpi_summary}.")
        if analysis.insights:
            headline_parts.append(analysis.insights[0].description)
            if len(analysis.insights) > 1:
                headline_parts.append(analysis.insights[1].description)

        direct_answer = " ".join(headline_parts) if headline_parts else (
            f"Query completed in {execution.execution_time_ms} ms, returning {execution.row_count} rows."
        )

        # Evidence-based recommendations
        recommendations: List[str] = []
        if understanding.analytical_intent == "correlation" and analysis.correlations:
            recommendations.append(
                "Run controlled regional budget experiments before scaling ad spend, as observational correlation does not guarantee marginal ROI causality."
            )
        elif analysis.anomalies:
            recommendations.append(
                "Audit promotional discount tiers and order mix in the flagged outlier periods/segments to verify margin impact."
            )
        elif understanding.analytical_intent in ("ranking", "segmentation") and len(analysis.insights) >= 2:
            recommendations.append(
                "Prioritize inventory availability and account retention in the top-performing segment while reviewing pricing/discount rules in the lowest-performing group."
            )
        else:
            recommendations.append(
                "Drill down by Sub-Category or Customer Segment to isolate unit volume drivers from promotional discount effects."
            )

        limitations = list(analysis.uncertainty_notes)
        if execution.truncated:
            limitations.append(
                f"Query output was capped at the configured safety limit of {validation.enforced_row_limit} rows."
            )

        key_metrics = list(analysis.key_metrics)
        insights = list(analysis.insights)
        if forecast:
            key_metrics.append(
                KeyMetricCard(
                    label=f"Forecast Trend ({forecast.periods_ahead} Mo)",
                    value=f"{forecast.growth_rate_pct:+.1f}%",
                    trend="up" if forecast.trend_direction == "upward" else "down" if forecast.trend_direction == "downward" else "neutral",
                )
            )
            insights.append(
                InsightItem(
                    title="Time-Series Forecast & Confidence Bands",
                    description=forecast.summary,
                    supporting_metric=f"{forecast.model_type}",
                    severity="info",
                )
            )
            recommendations.append("Track order velocity against the 95% upper and lower projection intervals to intercept drift early.")

        if simulation:
            key_metrics.append(
                KeyMetricCard(
                    label="What-If Profit Delta",
                    value=f"${simulation.delta_value:+,.2f}",
                    delta=f"{simulation.delta_pct:+.1f}%",
                    trend="up" if simulation.delta_value >= 0 else "down",
                )
            )
            insights.append(
                InsightItem(
                    title="Counterfactual Elasticity Impact",
                    description=simulation.formula_explanation,
                    supporting_metric=f"Δ {simulation.delta_pct:+.1f}%",
                    severity="positive" if simulation.delta_value >= 0 else "warning",
                )
            )
            recommendations.append(simulation.executive_recommendation)

        return AnalyticalReportOutput(
            session_id=session_id,
            question=understanding.original_question,
            status="success",
            direct_answer=direct_answer,
            key_metrics=key_metrics,
            insights=insights,
            anomalies=analysis.anomalies,
            recommendations=recommendations,
            sql_query=validation.validated_sql,
            sql_explanation=sql_output.explanation,
            data_limitations=limitations,
            confidence_level="High" if execution.row_count >= 5 else "Medium",
            visualization=visualization,
            execution=execution,
            query_understanding=understanding,
            validation=validation,
            forecast=forecast,
            simulation=simulation,
            agent_trace=agent_trace,
            active_filters=active_filters,
            cached_hit=cached_hit,
            total_duration_ms=total_duration_ms,
        )


reporting_agent = ReportingAgent()
