"""Central Multi-Agent Orchestrator managing workflow state, security gates, retries, caching, and observability."""
import hashlib
import re
import time
import uuid
from typing import Any, Dict, List, Optional

from app.agents.data_analysis import data_analysis_agent
from app.agents.query_execution import query_execution_agent
from app.agents.query_understanding import query_understanding_agent
from app.agents.reporting import reporting_agent
from app.agents.schema_discovery import schema_discovery_agent
from app.agents.sql_validation import sql_validation_agent
from app.agents.text_to_sql import text_to_sql_agent
from app.agents.visualization import visualization_agent
from app.analytics.forecasting import forecasting_engine, simulation_engine
from app.core.config import settings
from app.models.schemas import (
    AgentTraceStep,
    AnalyticalReportOutput,
    AskQuestionRequest,
    SQLValidationOutput,
    TextToSQLOutput,
)


class InsightFlowOrchestrator:
    """
    Coordinates the 8-agent analytical pipeline:
    User Question -> Agent 2 (Schema Discovery) -> Agent 1 (Query Understanding) ->
    Agent 3 (Text-to-SQL) -> Agent 4 (SQL Validation & Security) -> Agent 5 (Query Execution) ->
    Agent 6 (Data Analysis & Insights) -> Agent 7 (Visualization) -> Agent 8 (Response & Reporting).
    """

    def __init__(self) -> None:
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._query_cache: Dict[str, AnalyticalReportOutput] = {}
        self._history: List[Dict[str, Any]] = []
        self._saved_analyses: List[Dict[str, Any]] = []
        self._metrics: Dict[str, Any] = {
            "total_requests": 0,
            "successful_workflows": 0,
            "security_blocked_count": 0,
            "unanswerable_count": 0,
            "clarification_count": 0,
            "empty_result_count": 0,
            "query_failures": 0,
            "sql_retry_count": 0,
            "cache_hits": 0,
            "total_sql_execution_ms": 0.0,
            "total_workflow_ms": 0.0,
        }

    def reset_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def invalidate_cache(self, dataset_id: Optional[str] = None) -> None:
        if dataset_id is None:
            self._query_cache.clear()
        else:
            keys_to_remove = [k for k in self._query_cache if k.startswith(f"{dataset_id}:")]
            for k in keys_to_remove:
                self._query_cache.pop(k, None)

    def run_workflow(
        self,
        request: AskQuestionRequest,
        custom_sql_override: Optional[str] = None,
        timeout_override: Optional[float] = None,
    ) -> AnalyticalReportOutput:
        workflow_start = time.perf_counter()
        self._metrics["total_requests"] += 1

        if request.reset_context:
            self.reset_session(request.session_id)

        session_ctx = self._sessions.get(request.session_id, {})
        if session_ctx.get("dataset_id") and session_ctx["dataset_id"] != request.dataset_id:
            session_ctx = {}

        trace: List[AgentTraceStep] = []

        # --- Stage 1: Data Discovery & Schema Agent (Agent 2) ---
        t0 = time.perf_counter()
        schema = schema_discovery_agent.discover(request.dataset_id)
        t_schema_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        trace.append(
            AgentTraceStep(
                agent_name="Data Discovery & Schema Agent",
                stage_label="Inspecting schema",
                status="completed",
                duration_ms=t_schema_ms,
                summary=f"Discovered {len(schema.tables)} table(s) and {len(schema.relationships)} relationship(s).",
            )
        )

        # --- Stage 2: Query Understanding Agent (Agent 1) ---
        t0 = time.perf_counter()
        understanding = query_understanding_agent.understand(
            question=request.question,
            schema=schema,
            conversation_context=session_ctx,
        )
        t_understand_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        if understanding.needs_clarification:
            self._metrics["clarification_count"] += 1
            trace.append(
                AgentTraceStep(
                    agent_name="Query Understanding Agent",
                    stage_label="Understanding question",
                    status="completed",
                    duration_ms=t_understand_ms,
                    summary="Ambiguous request detected; requesting user clarification.",
                )
            )
            total_ms = round((time.perf_counter() - workflow_start) * 1000.0, 2)
            return AnalyticalReportOutput(
                session_id=request.session_id,
                question=request.question,
                status="clarification_needed",
                direct_answer=understanding.clarification_question or "Please clarify your analytical question.",
                query_understanding=understanding,
                agent_trace=trace,
                total_duration_ms=total_ms,
            )

        if understanding.analytical_intent == "unanswerable" and not custom_sql_override:
            self._metrics["unanswerable_count"] += 1
            trace.append(
                AgentTraceStep(
                    agent_name="Query Understanding Agent",
                    stage_label="Understanding question",
                    status="completed",
                    duration_ms=t_understand_ms,
                    summary=f"Question cannot be answered by schema: {understanding.unanswerable_reason}",
                )
            )
            total_ms = round((time.perf_counter() - workflow_start) * 1000.0, 2)
            return AnalyticalReportOutput(
                session_id=request.session_id,
                question=request.question,
                status="unanswerable",
                direct_answer=understanding.unanswerable_reason or "This question cannot be answered using the current dataset.",
                data_limitations=[understanding.unanswerable_reason or "Required columns or tables are absent."],
                confidence_level="Low",
                query_understanding=understanding,
                agent_trace=trace,
                total_duration_ms=total_ms,
            )

        trace.append(
            AgentTraceStep(
                agent_name="Query Understanding Agent",
                stage_label="Understanding question",
                status="completed",
                duration_ms=t_understand_ms,
                summary=(
                    f"Intent='{understanding.analytical_intent}', metrics={understanding.metrics}, "
                    f"dimensions={understanding.dimensions}, follow_up={understanding.is_follow_up}."
                ),
            )
        )

        max_rows = request.max_rows_override or settings.max_query_rows
        cache_key = (
            f"{request.dataset_id}:{ hashlib.sha256((understanding.model_dump_json() + str(custom_sql_override) + str(max_rows)).encode()).hexdigest()[:16] }"
        )
        if not request.simulate_gemini_failure and not timeout_override and cache_key in self._query_cache:
            self._metrics["cache_hits"] += 1
            cached_report = self._query_cache[cache_key].model_copy(deep=True)
            cached_report.cached_hit = True
            self._update_session_context(request.session_id, request.dataset_id, understanding, cached_report.sql_query)
            return cached_report

        # --- Stage 3 & 4: Text-to-SQL Agent + SQL Validation & Security Agent (with bounded retry loop) ---
        repair_hint: Optional[str] = None
        sql_output: Optional[TextToSQLOutput] = None
        validation: Optional[SQLValidationOutput] = None

        max_retries = 0 if custom_sql_override else settings.max_sql_retries
        for attempt in range(max_retries + 1):
            t0 = time.perf_counter()
            if custom_sql_override:
                sql_output = TextToSQLOutput(
                    sql=custom_sql_override,
                    expected_columns=[],
                    target_tables=[],
                    explanation="Custom SQL provided for validation and execution.",
                    analytical_intent=understanding.analytical_intent,
                    generation_method="deterministic_compiler",
                )
                gen_meta = {"provider": "custom_override", "duration_ms": 0.1}
            else:
                sql_output, gen_meta = text_to_sql_agent.generate_sql(
                    understanding=understanding,
                    schema=schema,
                    repair_hint=repair_hint,
                    local_only=request.local_only,
                    simulate_failure=request.simulate_gemini_failure,
                )
            t_sql_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            trace.append(
                AgentTraceStep(
                    agent_name="Text-to-SQL Agent",
                    stage_label="Generating SQL",
                    status="completed",
                    duration_ms=t_sql_ms,
                    summary=f"Generated SQL via {gen_meta.get('provider', sql_output.generation_method)} (attempt {attempt + 1}).",
                )
            )

            t0 = time.perf_counter()
            validation = sql_validation_agent.validate(
                sql=sql_output.sql,
                schema=schema,
                max_rows=max_rows,
            )
            t_val_ms = round((time.perf_counter() - t0) * 1000.0, 2)

            if not validation.is_safe:
                self._metrics["security_blocked_count"] += 1
                trace.append(
                    AgentTraceStep(
                        agent_name="SQL Validation & Security Agent",
                        stage_label="Validating query",
                        status="blocked",
                        duration_ms=t_val_ms,
                        summary=f"Security violation blocked: {'; '.join(validation.security_violations)}",
                    )
                )
                total_ms = round((time.perf_counter() - workflow_start) * 1000.0, 2)
                self._record_history(request, sql_output.sql, "security_blocked", total_ms, 0)
                return AnalyticalReportOutput(
                    session_id=request.session_id,
                    question=request.question,
                    status="security_blocked",
                    direct_answer=(
                        "Security Policy Violation: Only read-only analytical SELECT queries are permitted. "
                        + " ".join(validation.security_violations)
                    ),
                    sql_query=sql_output.sql,
                    sql_explanation="Blocked prior to execution by SQL Validation & Security Agent.",
                    query_understanding=understanding,
                    validation=validation,
                    agent_trace=trace,
                    total_duration_ms=total_ms,
                )

            if validation.is_valid:
                trace.append(
                    AgentTraceStep(
                        agent_name="SQL Validation & Security Agent",
                        stage_label="Validating query",
                        status="completed",
                        duration_ms=t_val_ms,
                        summary=f"Verified read-only SELECT against {validation.referenced_tables} (limit={validation.enforced_row_limit}).",
                    )
                )
                break

            trace.append(
                AgentTraceStep(
                    agent_name="SQL Validation & Security Agent",
                    stage_label="Validating query",
                    status="failed",
                    duration_ms=t_val_ms,
                    summary=f"Validation error: {'; '.join(validation.schema_errors + validation.syntax_errors)}",
                )
            )
            if attempt < max_retries:
                self._metrics["sql_retry_count"] += 1
                repair_hint = validation.repair_suggestion

        assert sql_output is not None and validation is not None

        if not validation.is_valid:
            self._metrics["query_failures"] += 1
            total_ms = round((time.perf_counter() - workflow_start) * 1000.0, 2)
            err_details = "; ".join(validation.schema_errors + validation.syntax_errors)
            self._record_history(request, sql_output.sql, "error", total_ms, 0)
            return AnalyticalReportOutput(
                session_id=request.session_id,
                question=request.question,
                status="error",
                direct_answer=f"Query validation failed: {err_details}",
                sql_query=sql_output.sql,
                sql_explanation=sql_output.explanation,
                data_limitations=[err_details],
                confidence_level="Low",
                query_understanding=understanding,
                validation=validation,
                agent_trace=trace,
                total_duration_ms=total_ms,
            )

        # --- Stage 5: Query Execution Agent (Agent 5) ---
        t0 = time.perf_counter()
        execution = query_execution_agent.execute(
            dataset_id=request.dataset_id,
            validation=validation,
            max_rows=max_rows,
            timeout_seconds=timeout_override if timeout_override is not None else settings.query_timeout_seconds,
        )
        t_exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self._metrics["total_sql_execution_ms"] += execution.execution_time_ms

        if execution.status in ("error", "timeout", "blocked"):
            self._metrics["query_failures"] += 1
            trace.append(
                AgentTraceStep(
                    agent_name="Query Execution Agent",
                    stage_label="Executing query",
                    status="failed",
                    duration_ms=t_exec_ms,
                    summary=execution.error_message or f"Execution terminated with status '{execution.status}'.",
                )
            )
            total_ms = round((time.perf_counter() - workflow_start) * 1000.0, 2)
            self._record_history(request, validation.validated_sql, "error", total_ms, 0)
            return AnalyticalReportOutput(
                session_id=request.session_id,
                question=request.question,
                status="error",
                direct_answer=execution.error_message or "Query execution failed.",
                sql_query=validation.validated_sql,
                sql_explanation=sql_output.explanation,
                execution=execution,
                query_understanding=understanding,
                validation=validation,
                agent_trace=trace,
                total_duration_ms=total_ms,
            )

        if execution.status == "empty":
            self._metrics["empty_result_count"] += 1

        trace.append(
            AgentTraceStep(
                agent_name="Query Execution Agent",
                stage_label="Executing query",
                status="completed",
                duration_ms=t_exec_ms,
                summary=f"Retrieved {execution.row_count} row(s) in {execution.execution_time_ms} ms.",
            )
        )

        # --- Stage 6: Data Analysis & Insights Agent (Agent 6) ---
        t0 = time.perf_counter()
        analysis = data_analysis_agent.analyze(execution=execution, understanding=understanding)
        t_analysis_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        trace.append(
            AgentTraceStep(
                agent_name="Data Analysis & Insights Agent",
                stage_label="Analyzing results",
                status="completed",
                duration_ms=t_analysis_ms,
                summary=f"Computed {len(analysis.key_metrics)} KPI(s), {len(analysis.insights)} insight(s), and {len(analysis.anomalies)} anomaly alert(s).",
            )
        )

        # --- Stage 7: Visualization Agent (Agent 7) ---
        t0 = time.perf_counter()
        visualization = visualization_agent.build_visualization(execution=execution, understanding=understanding)
        t_viz_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        trace.append(
            AgentTraceStep(
                agent_name="Visualization Agent",
                stage_label="Building visualization",
                status="completed",
                duration_ms=t_viz_ms,
                summary=f"Selected '{visualization.chart_type}' visualization ({len(visualization.chart_data)} data points).",
            )
        )

        # --- Stage 8: Response & Reporting Agent (Agent 8) ---
        t0 = time.perf_counter()
        active_filters = {f.column: f.value for f in understanding.filters}
        if understanding.limit:
            active_filters["top_n_limit"] = understanding.limit
        if understanding.date_range_start and understanding.date_range_end:
            active_filters["date_range"] = f"{understanding.date_range_start} to {understanding.date_range_end}"

        total_ms = round((time.perf_counter() - workflow_start) * 1000.0, 2)
        t_rep_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        trace.append(
            AgentTraceStep(
                agent_name="Response & Reporting Agent",
                stage_label="Preparing report",
                status="completed",
                duration_ms=t_rep_ms,
                summary="Synthesized final executive response, KPI cards, recommendations, and SQL transparency report.",
            )
        )

        # --- Advanced Analytics: Predictive Forecasting & What-If Simulation Detection ---
        forecast_output = None
        simulation_output = None
        q_lower = request.question.lower()

        if any(w in q_lower for w in ("forecast", "predict", "projection", "future revenue", "future sales", "next months", "next quarter")):
            try:
                time_col = understanding.time_dimension or "order_month"
                metric_col = understanding.metrics[0] if understanding.metrics else "sales"
                forecast_output = forecasting_engine.forecast_from_database(
                    dataset_id=request.dataset_id,
                    metric=metric_col,
                    time_dim=time_col,
                    periods_ahead=6,
                )
            except Exception:
                pass

        if any(w in q_lower for w in ("what if", "simulate", "scenario", "what happens if")):
            try:
                price_p = 0.0
                spend_p = 0.0
                disc_p = 0.0
                p_m = re.search(r"price\s*(?:increase|decrease|by)?\s*([+-]?\d+(?:\.\d+)?)\s*%", q_lower)
                if p_m:
                    price_p = float(p_m.group(1))
                    if "decrease" in q_lower and price_p > 0:
                        price_p = -price_p
                m_m = re.search(r"(?:marketing|spend|ad|advertising)\s*(?:increase|decrease|by)?\s*([+-]?\d+(?:\.\d+)?)\s*%", q_lower)
                if m_m:
                    spend_p = float(m_m.group(1))
                    if "decrease" in q_lower and spend_p > 0:
                        spend_p = -spend_p
                simulation_output = simulation_engine.simulate(
                    dataset_id=request.dataset_id,
                    price_change_pct=price_p if price_p != 0.0 else 5.0,
                    marketing_change_pct=spend_p,
                    discount_change_pct=disc_p,
                )
            except Exception:
                pass

        report = reporting_agent.build_report(
            session_id=request.session_id,
            understanding=understanding,
            sql_output=sql_output,
            validation=validation,
            execution=execution,
            analysis=analysis,
            visualization=visualization,
            agent_trace=trace,
            active_filters=active_filters,
            total_duration_ms=total_ms,
            cached_hit=False,
            forecast=forecast_output,
            simulation=simulation_output,
        )

        self._metrics["successful_workflows"] += 1
        self._metrics["total_workflow_ms"] += total_ms

        self._query_cache[cache_key] = report
        self._update_session_context(request.session_id, request.dataset_id, understanding, validation.validated_sql)
        self._record_history(request, validation.validated_sql, report.status, total_ms, execution.row_count)

        return report

    def _update_session_context(
        self,
        session_id: str,
        dataset_id: str,
        understanding: Any,
        last_sql: str,
    ) -> None:
        self._sessions[session_id] = {
            "dataset_id": dataset_id,
            "last_understanding": understanding,
            "last_sql": last_sql,
            "updated_at": time.time(),
        }

    def _record_history(
        self,
        request: AskQuestionRequest,
        sql_query: str,
        status: str,
        duration_ms: float,
        row_count: int,
    ) -> None:
        self._history.insert(
            0,
            {
                "id": str(uuid.uuid4())[:8],
                "question": request.question,
                "dataset_id": request.dataset_id,
                "session_id": request.session_id,
                "sql_query": sql_query,
                "status": status,
                "row_count": row_count,
                "duration_ms": duration_ms,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            },
        )
        self._history = self._history[:100]

    def get_history(self) -> List[Dict[str, Any]]:
        return self._history

    def get_saved_analyses(self) -> List[Dict[str, Any]]:
        return self._saved_analyses

    def save_analysis(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        item = {
            "id": str(uuid.uuid4())[:8],
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            **payload,
        }
        self._saved_analyses.insert(0, item)
        return item

    def delete_saved_analysis(self, analysis_id: str) -> bool:
        before = len(self._saved_analyses)
        self._saved_analyses = [a for a in self._saved_analyses if a["id"] != analysis_id]
        return len(self._saved_analyses) < before

    def get_observability_summary(self) -> Dict[str, Any]:
        total = max(1, self._metrics["total_requests"])
        succ = max(1, self._metrics["successful_workflows"])
        return {
            **self._metrics,
            "workflow_completion_rate_pct": round((self._metrics["successful_workflows"] / total) * 100.0, 1),
            "avg_sql_execution_ms": round(self._metrics["total_sql_execution_ms"] / succ, 2),
            "avg_workflow_ms": round(self._metrics["total_workflow_ms"] / succ, 2),
            "active_sessions": len(self._sessions),
            "cached_queries": len(self._query_cache),
        }


orchestrator = InsightFlowOrchestrator()
