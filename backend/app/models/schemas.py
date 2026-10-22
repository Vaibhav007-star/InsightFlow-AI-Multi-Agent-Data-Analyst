"""Pydantic data models for InsightFlow AI's 8-agent architecture and API contracts (Pydantic v1 & v2 compatible)."""
import json
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CompatBaseModel(BaseModel):
    """Compatibility base model supporting both Pydantic v1 and Pydantic v2 environments."""

    def model_dump(self, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        if hasattr(super(), "model_dump"):
            return super().model_dump(*args, **kwargs)  # type: ignore
        return self.dict(*args, **kwargs)

    def model_dump_json(self, *args: Any, **kwargs: Any) -> str:
        if hasattr(super(), "model_dump_json"):
            return super().model_dump_json(*args, **kwargs)  # type: ignore
        return self.json(*args, **kwargs)

    def model_copy(self, *args: Any, **kwargs: Any) -> Any:
        if hasattr(super(), "model_copy"):
            return super().model_copy(*args, **kwargs)  # type: ignore
        return self.copy(*args, **kwargs)

    @classmethod
    def model_validate_json(cls, raw_json: str) -> Any:
        if hasattr(super(), "model_validate_json"):
            return super().model_validate_json(raw_json)  # type: ignore
        return cls.parse_raw(raw_json)


# --- Agent 1: Query Understanding ---
class FilterCondition(CompatBaseModel):
    column: str
    operator: Literal["=", "!=", ">", "<", ">=", "<=", "IN", "LIKE", "BETWEEN"] = "="
    value: Any


class QueryUnderstandingOutput(CompatBaseModel):
    original_question: str
    normalized_question: str
    analytical_intent: Literal[
        "summary",
        "trend",
        "ranking",
        "segmentation",
        "comparison",
        "correlation",
        "anomaly",
        "join_analysis",
        "unanswerable",
        "ambiguous",
    ]
    metrics: List[str] = Field(default_factory=list)
    dimensions: List[str] = Field(default_factory=list)
    filters: List[FilterCondition] = Field(default_factory=list)
    time_dimension: Optional[str] = None
    time_grain: Optional[Literal["day", "month", "quarter", "year"]] = None
    date_range_start: Optional[str] = None
    date_range_end: Optional[str] = None
    comparison_type: Optional[str] = None
    sort_by: Optional[str] = None
    sort_order: Literal["ASC", "DESC"] = "DESC"
    limit: Optional[int] = None
    requires_join: bool = False
    is_follow_up: bool = False
    needs_clarification: bool = False
    clarification_question: Optional[str] = None
    unanswerable_reason: Optional[str] = None
    referenced_unknown_columns: List[str] = Field(default_factory=list)


# --- Agent 2: Data Discovery and Schema ---
class ColumnProfile(CompatBaseModel):
    name: str
    data_type: str
    semantic_role: Literal["date", "numerical", "categorical", "identifier", "text"]
    nullable: bool = True
    is_primary_key: bool = False
    missing_count: int = 0
    missing_pct: float = 0.0
    distinct_count: int = 0
    sample_values: List[Any] = Field(default_factory=list)
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    mean_value: Optional[float] = None


class ForeignKeyRelation(CompatBaseModel):
    from_table: str
    from_column: str
    to_table: str
    to_column: str


class TableSchema(CompatBaseModel):
    table_name: str
    row_count: int
    duplicate_row_count: int = 0
    columns: List[ColumnProfile] = Field(default_factory=list)
    primary_keys: List[str] = Field(default_factory=list)
    foreign_keys: List[ForeignKeyRelation] = Field(default_factory=list)
    sample_rows: List[Dict[str, Any]] = Field(default_factory=list)
    quality_alerts: List[str] = Field(default_factory=list)


class SchemaDiscoveryOutput(CompatBaseModel):
    dataset_id: str
    dataset_name: str
    dialect: Literal["sqlite", "postgresql"] = "sqlite"
    tables: List[TableSchema] = Field(default_factory=list)
    relationships: List[ForeignKeyRelation] = Field(default_factory=list)
    overall_quality_score: float = 100.0
    quality_warnings: List[str] = Field(default_factory=list)


# --- Agent 3: Text-to-SQL ---
class TextToSQLOutput(CompatBaseModel):
    sql: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    expected_columns: List[str] = Field(default_factory=list)
    target_tables: List[str] = Field(default_factory=list)
    explanation: str
    analytical_intent: str
    generation_method: Literal["gemini_ai", "deterministic_compiler"] = "deterministic_compiler"


# --- Agent 4: SQL Validation and Security ---
class SQLValidationOutput(CompatBaseModel):
    is_valid: bool
    is_safe: bool
    validated_sql: str
    statement_type: str = "SELECT"
    referenced_tables: List[str] = Field(default_factory=list)
    referenced_columns: List[str] = Field(default_factory=list)
    security_violations: List[str] = Field(default_factory=list)
    schema_errors: List[str] = Field(default_factory=list)
    syntax_errors: List[str] = Field(default_factory=list)
    enforced_row_limit: int = 500
    repair_suggestion: Optional[str] = None


# --- Agent 5: Query Execution ---
class QueryExecutionOutput(CompatBaseModel):
    status: Literal["success", "empty", "error", "timeout", "blocked"]
    columns: List[str] = Field(default_factory=list)
    column_types: Dict[str, str] = Field(default_factory=dict)
    rows: List[Dict[str, Any]] = Field(default_factory=list)
    row_count: int = 0
    truncated: bool = False
    execution_time_ms: float = 0.0
    error_message: Optional[str] = None


# --- Agent 6: Data Analysis and Insights ---
class KeyMetricCard(CompatBaseModel):
    label: str
    value: str
    numeric_value: Optional[float] = None
    delta: Optional[str] = None
    trend: Optional[Literal["up", "down", "neutral"]] = "neutral"


class InsightItem(CompatBaseModel):
    title: str
    description: str
    supporting_metric: str
    severity: Literal["info", "positive", "warning", "anomaly"] = "info"


class DataAnalysisOutput(CompatBaseModel):
    summary_statistics: Dict[str, Any] = Field(default_factory=dict)
    key_metrics: List[KeyMetricCard] = Field(default_factory=list)
    insights: List[InsightItem] = Field(default_factory=list)
    anomalies: List[str] = Field(default_factory=list)
    correlations: Dict[str, float] = Field(default_factory=dict)
    period_comparison: Optional[Dict[str, Any]] = None
    uncertainty_notes: List[str] = Field(default_factory=list)


# --- Agent 7: Visualization ---
class ChartSeriesConfig(CompatBaseModel):
    data_key: str
    name: str
    color: str = "#4f46e5"


class VisualizationOutput(CompatBaseModel):
    chart_type: Literal["line", "bar", "horizontal_bar", "pie", "scatter", "histogram", "table"]
    title: str
    subtitle: str = ""
    x_axis_key: str = ""
    x_axis_label: str = ""
    y_axis_label: str = ""
    series: List[ChartSeriesConfig] = Field(default_factory=list)
    chart_data: List[Dict[str, Any]] = Field(default_factory=list)
    selection_rationale: str = ""
    recommend_table_only: bool = False


# --- Advanced Analytics: Predictive Forecasting & What-If Simulation ---
class ForecastDataPoint(CompatBaseModel):
    ds: str
    actual: Optional[float] = None
    forecast: Optional[float] = None
    lower_80: Optional[float] = None
    upper_80: Optional[float] = None
    lower_95: Optional[float] = None
    upper_95: Optional[float] = None


class ForecastResult(CompatBaseModel):
    metric_name: str
    time_grain: str = "month"
    periods_ahead: int = 6
    trend_direction: Literal["upward", "downward", "stable"] = "upward"
    growth_rate_pct: float = 0.0
    model_type: str = "Holt-Winters Double Exponential Smoothing"
    confidence_level: str = "95%"
    summary: str = ""
    points: List[ForecastDataPoint] = Field(default_factory=list)


class SimulationFactor(CompatBaseModel):
    variable_name: str
    display_name: str
    baseline_value: float
    adjusted_value: float
    percentage_change: float
    elasticity_coefficient: float


class WhatIfSimulationResult(CompatBaseModel):
    scenario_name: str
    target_metric: str
    baseline_outcome: float
    simulated_outcome: float
    delta_value: float
    delta_pct: float
    factors: List[SimulationFactor] = Field(default_factory=list)
    formula_explanation: str = ""
    executive_recommendation: str = ""
    risk_level: Literal["Low", "Moderate", "High"] = "Moderate"


class ForecastRequest(CompatBaseModel):
    dataset_id: str = "kaggle_superstore"
    metric: str = "sales"
    time_dimension: str = "order_month"
    periods_ahead: int = 6


class SimulationRequest(CompatBaseModel):
    dataset_id: str = "kaggle_superstore"
    price_change_pct: float = 0.0
    marketing_change_pct: float = 0.0
    discount_change_pct: float = 0.0


# --- Agent 8: Response and Reporting ---
class AgentTraceStep(CompatBaseModel):
    agent_name: str
    stage_label: str
    status: Literal["completed", "failed", "skipped", "blocked"]
    duration_ms: float
    summary: str


class AnalyticalReportOutput(CompatBaseModel):
    session_id: str
    question: str
    status: Literal["success", "clarification_needed", "unanswerable", "security_blocked", "error"]
    direct_answer: str
    key_metrics: List[KeyMetricCard] = Field(default_factory=list)
    insights: List[InsightItem] = Field(default_factory=list)
    anomalies: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    sql_query: str = ""
    sql_explanation: str = ""
    data_limitations: List[str] = Field(default_factory=list)
    confidence_level: Literal["High", "Medium", "Low"] = "High"
    visualization: Optional[VisualizationOutput] = None
    execution: Optional[QueryExecutionOutput] = None
    query_understanding: Optional[QueryUnderstandingOutput] = None
    validation: Optional[SQLValidationOutput] = None
    forecast: Optional[ForecastResult] = None
    simulation: Optional[WhatIfSimulationResult] = None
    agent_trace: List[AgentTraceStep] = Field(default_factory=list)
    active_filters: Dict[str, Any] = Field(default_factory=dict)
    cached_hit: bool = False
    total_duration_ms: float = 0.0


# --- API Request / Session Models ---
class AskQuestionRequest(CompatBaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    dataset_id: str = "kaggle_superstore"
    session_id: str = "default_session"
    reset_context: bool = False
    local_only: Optional[bool] = None
    simulate_gemini_failure: bool = False
    max_rows_override: Optional[int] = None


class SaveAnalysisRequest(CompatBaseModel):
    title: str
    question: str
    dataset_id: str
    sql_query: str
    direct_answer: str
    chart_type: str = "bar"
    notes: str = ""
