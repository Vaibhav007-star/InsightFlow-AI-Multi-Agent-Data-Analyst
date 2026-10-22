export interface DatasetItem {
  dataset_id: string;
  name: string;
  source_type: string;
  source_url: string;
  description: string;
}

export interface ColumnProfile {
  name: string;
  data_type: string;
  semantic_role: 'date' | 'numerical' | 'categorical' | 'identifier' | 'text';
  nullable: boolean;
  is_primary_key: boolean;
  missing_count: number;
  missing_pct: number;
  distinct_count: number;
  sample_values: any[];
  min_value?: any;
  max_value?: any;
  mean_value?: number | null;
}

export interface ForeignKeyRelation {
  from_table: string;
  from_column: string;
  to_table: string;
  to_column: string;
}

export interface TableSchema {
  table_name: string;
  row_count: number;
  duplicate_row_count: number;
  columns: ColumnProfile[];
  primary_keys: string[];
  foreign_keys: ForeignKeyRelation[];
  sample_rows: Record<string, any>[];
  quality_alerts: string[];
}

export interface SchemaDiscoveryOutput {
  dataset_id: string;
  dataset_name: string;
  dialect: string;
  tables: TableSchema[];
  relationships: ForeignKeyRelation[];
  overall_quality_score: number;
  quality_warnings: string[];
}

export interface KeyMetricCard {
  label: string;
  value: string;
  numeric_value?: number | null;
  delta?: string | null;
  trend?: 'up' | 'down' | 'neutral';
}

export interface InsightItem {
  title: string;
  description: string;
  supporting_metric: string;
  severity: 'info' | 'positive' | 'warning' | 'anomaly';
}

export interface ChartSeriesConfig {
  data_key: string;
  name: string;
  color: string;
}

export interface VisualizationOutput {
  chart_type: 'line' | 'bar' | 'horizontal_bar' | 'pie' | 'scatter' | 'histogram' | 'table';
  title: string;
  subtitle: string;
  x_axis_key: string;
  x_axis_label: string;
  y_axis_label: string;
  series: ChartSeriesConfig[];
  chart_data: Record<string, any>[];
  selection_rationale: string;
  recommend_table_only: boolean;
}

export interface QueryExecutionOutput {
  status: 'success' | 'empty' | 'error' | 'timeout' | 'blocked';
  columns: string[];
  column_types: Record<string, string>;
  rows: Record<string, any>[];
  row_count: number;
  truncated: boolean;
  execution_time_ms: number;
  error_message?: string | null;
}

export interface AgentTraceStep {
  agent_name: string;
  stage_label: string;
  status: 'completed' | 'failed' | 'skipped' | 'blocked';
  duration_ms: number;
  summary: string;
}

export interface ForecastDataPoint {
  ds: string;
  actual?: number | null;
  forecast?: number | null;
  lower_80?: number | null;
  upper_80?: number | null;
  lower_95?: number | null;
  upper_95?: number | null;
}

export interface ForecastResult {
  metric_name: string;
  time_grain: string;
  periods_ahead: number;
  trend_direction: 'upward' | 'downward' | 'stable';
  growth_rate_pct: number;
  model_type: string;
  confidence_level: string;
  summary: string;
  points: ForecastDataPoint[];
}

export interface SimulationFactor {
  variable_name: string;
  display_name: string;
  baseline_value: number;
  adjusted_value: number;
  percentage_change: number;
  elasticity_coefficient: number;
}

export interface WhatIfSimulationResult {
  scenario_name: string;
  target_metric: string;
  baseline_outcome: number;
  simulated_outcome: number;
  delta_value: number;
  delta_pct: number;
  factors: SimulationFactor[];
  formula_explanation: string;
  executive_recommendation: string;
  risk_level: 'Low' | 'Moderate' | 'High';
}

export interface AnalyticalReportOutput {
  session_id: string;
  question: string;
  status: 'success' | 'clarification_needed' | 'unanswerable' | 'security_blocked' | 'error';
  direct_answer: string;
  key_metrics: KeyMetricCard[];
  insights: InsightItem[];
  anomalies: string[];
  recommendations: string[];
  sql_query: string;
  sql_explanation: string;
  data_limitations: string[];
  confidence_level: 'High' | 'Medium' | 'Low';
  visualization?: VisualizationOutput | null;
  execution?: QueryExecutionOutput | null;
  forecast?: ForecastResult | null;
  simulation?: WhatIfSimulationResult | null;
  agent_trace: AgentTraceStep[];
  active_filters: Record<string, any>;
  cached_hit: boolean;
  total_duration_ms: number;
}
