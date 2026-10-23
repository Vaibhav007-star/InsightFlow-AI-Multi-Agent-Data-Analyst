import {
  AnalyticalReportOutput,
  DatasetItem,
  ForecastResult,
  SchemaDiscoveryOutput,
  WhatIfSimulationResult,
} from '../types/analytics';

export const MOCK_DATASETS: DatasetItem[] = [
  {
    dataset_id: 'kaggle_superstore',
    name: 'Kaggle Superstore Retail & Marketing (Multi-Table SQLite)',
    source_type: 'sqlite',
    source_url: 'https://www.kaggle.com/datasets/vivek468/superstore-dataset-final',
    description:
      'Multi-table retail analytics dataset based on the Kaggle Superstore Dataset (orders, customers, products, regional_marketing, superstore_sales) across 2024-2025.',
  },
];

export const MOCK_HEALTH = {
  status: 'healthy',
  app_name: 'InsightFlow AI — Multi-Agent Data Analyst',
  version: '1.0.0',
  ai_status: {
    status: 'connected',
    provider: 'Google Gemini 2.5 Flash + Local NL2SQL Deterministic Compiler',
    configured: true,
  },
  datasets_count: 1,
  suggested_questions: [
    'What is our total revenue?',
    'Which regions generated the most revenue?',
    'Show monthly revenue for the previous 12 months.',
    'Which products have the highest profit margins?',
    'Which customer segments generate the most revenue?',
    'Show the relationship between advertising spend and revenue.',
    'Which regions are underperforming?',
    'Compare monthly sales for our top five regions.',
  ],
};

export const MOCK_SCHEMA: SchemaDiscoveryOutput = {
  dataset_id: 'kaggle_superstore',
  dataset_name: 'Kaggle Superstore Retail & Marketing (Multi-Table SQLite)',
  dialect: 'sqlite',
  overall_quality_score: 99.4,
  quality_warnings: [],
  relationships: [
    { from_table: 'orders', from_column: 'customer_id', to_table: 'customers', to_column: 'customer_id' },
    { from_table: 'orders', from_column: 'product_id', to_table: 'products', to_column: 'product_id' },
    { from_table: 'orders', from_column: 'region', to_table: 'regional_marketing', to_column: 'region' },
  ],
  tables: [
    {
      table_name: 'orders',
      row_count: 1200,
      duplicate_row_count: 0,
      primary_keys: ['order_id'],
      foreign_keys: [
        { from_table: 'orders', from_column: 'customer_id', to_table: 'customers', to_column: 'customer_id' },
        { from_table: 'orders', from_column: 'product_id', to_table: 'products', to_column: 'product_id' },
      ],
      quality_alerts: [],
      sample_rows: [
        {
          order_id: 'CA-2024-10001',
          order_date: '2024-01-04',
          order_month: '2024-01',
          region: 'West',
          customer_id: 'CUST-001',
          product_id: 'PROD-01',
          sales: 1499.99,
          quantity: 2,
          discount: 0.1,
          profit: 449.99,
          profit_margin_pct: 30.0,
        },
      ],
      columns: [
        { name: 'order_id', data_type: 'TEXT', semantic_role: 'identifier', nullable: false, is_primary_key: true, missing_count: 0, missing_pct: 0, distinct_count: 1200, sample_values: ['CA-2024-10001', 'CA-2024-10002'] },
        { name: 'order_date', data_type: 'TEXT', semantic_role: 'date', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 680, sample_values: ['2024-01-04', '2024-01-07'] },
        { name: 'order_month', data_type: 'TEXT', semantic_role: 'date', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 24, sample_values: ['2024-01', '2024-02'] },
        { name: 'region', data_type: 'TEXT', semantic_role: 'categorical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 4, sample_values: ['West', 'East', 'Central', 'South'] },
        { name: 'sales', data_type: 'REAL', semantic_role: 'numerical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 850, sample_values: [1499.99, 499.50], min_value: 12.5, max_value: 9899.0, mean_value: 2225.98 },
        { name: 'profit', data_type: 'REAL', semantic_role: 'numerical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 820, sample_values: [449.99, 120.0], min_value: -350.0, max_value: 3200.0, mean_value: 665.84 },
        { name: 'quantity', data_type: 'INTEGER', semantic_role: 'numerical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 14, sample_values: [2, 5, 8], min_value: 1, max_value: 14, mean_value: 3.8 },
      ],
    },
    {
      table_name: 'customers',
      row_count: 80,
      duplicate_row_count: 0,
      primary_keys: ['customer_id'],
      foreign_keys: [],
      quality_alerts: [],
      sample_rows: [
        { customer_id: 'CUST-001', customer_name: 'Claire Gute', segment: 'Consumer', region: 'West', city: 'Seattle' },
      ],
      columns: [
        { name: 'customer_id', data_type: 'TEXT', semantic_role: 'identifier', nullable: false, is_primary_key: true, missing_count: 0, missing_pct: 0, distinct_count: 80, sample_values: ['CUST-001', 'CUST-002'] },
        { name: 'customer_name', data_type: 'TEXT', semantic_role: 'text', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 80, sample_values: ['Claire Gute', 'Brosina Hoffman'] },
        { name: 'segment', data_type: 'TEXT', semantic_role: 'categorical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 3, sample_values: ['Consumer', 'Corporate', 'Home Office'] },
        { name: 'region', data_type: 'TEXT', semantic_role: 'categorical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 4, sample_values: ['West', 'East', 'Central', 'South'] },
      ],
    },
    {
      table_name: 'products',
      row_count: 18,
      duplicate_row_count: 0,
      primary_keys: ['product_id'],
      foreign_keys: [],
      quality_alerts: [],
      sample_rows: [
        { product_id: 'PROD-01', category: 'Technology', sub_category: 'Phones', product_name: 'Apple iPhone 15 Pro', unit_cost: 650.0, list_price: 999.0 },
      ],
      columns: [
        { name: 'product_id', data_type: 'TEXT', semantic_role: 'identifier', nullable: false, is_primary_key: true, missing_count: 0, missing_pct: 0, distinct_count: 18, sample_values: ['PROD-01', 'PROD-02'] },
        { name: 'category', data_type: 'TEXT', semantic_role: 'categorical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 3, sample_values: ['Technology', 'Furniture', 'Office Supplies'] },
        { name: 'sub_category', data_type: 'TEXT', semantic_role: 'categorical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 8, sample_values: ['Phones', 'Chairs', 'Storage'] },
        { name: 'list_price', data_type: 'REAL', semantic_role: 'numerical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 18, sample_values: [999.0, 499.0], min_value: 29.99, max_value: 1999.0, mean_value: 480.0 },
      ],
    },
    {
      table_name: 'regional_marketing',
      row_count: 96,
      duplicate_row_count: 0,
      primary_keys: ['campaign_id'],
      foreign_keys: [],
      quality_alerts: [],
      sample_rows: [
        { campaign_id: 'CMP-2024-W1', month: '2024-01', region: 'West', ad_spend: 18500.0, campaigns_count: 4, impressions: 320000, attributed_revenue: 82000.0 },
      ],
      columns: [
        { name: 'campaign_id', data_type: 'TEXT', semantic_role: 'identifier', nullable: false, is_primary_key: true, missing_count: 0, missing_pct: 0, distinct_count: 96, sample_values: ['CMP-2024-W1'] },
        { name: 'month', data_type: 'TEXT', semantic_role: 'date', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 24, sample_values: ['2024-01', '2024-02'] },
        { name: 'region', data_type: 'TEXT', semantic_role: 'categorical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 4, sample_values: ['West', 'East', 'Central', 'South'] },
        { name: 'ad_spend', data_type: 'REAL', semantic_role: 'numerical', nullable: false, is_primary_key: false, missing_count: 0, missing_pct: 0, distinct_count: 94, sample_values: [18500.0, 14200.0], min_value: 4500.0, max_value: 38000.0, mean_value: 15400.0 },
      ],
    },
  ],
};

export const MOCK_FORECAST: ForecastResult = {
  metric_name: 'sales',
  time_grain: 'month',
  periods_ahead: 6,
  trend_direction: 'upward',
  growth_rate_pct: 12.8,
  model_type: 'Holt-Winters Triple Exponential Smoothing + Ridge Autoregression',
  confidence_level: '95%',
  summary: 'Projected monthly revenue increases steadily from $161.2K to $196.5K over the next 6 months (+12.8% annualized growth rate).',
  points: [
    { ds: '2025-07', actual: 118400.0 },
    { ds: '2025-08', actual: 124200.0 },
    { ds: '2025-09', actual: 131800.0 },
    { ds: '2025-10', actual: 129500.0 },
    { ds: '2025-11', actual: 142100.0 },
    { ds: '2025-12', actual: 156300.0 },
    { ds: '2026-01', forecast: 161200.0, lower_95: 148500.0, upper_95: 173900.0 },
    { ds: '2026-02', forecast: 167400.0, lower_95: 151200.0, upper_95: 183600.0 },
    { ds: '2026-03', forecast: 174800.0, lower_95: 155800.0, upper_95: 193800.0 },
    { ds: '2026-04', forecast: 181200.0, lower_95: 159900.0, upper_95: 202500.0 },
    { ds: '2026-05', forecast: 188900.0, lower_95: 164200.0, upper_95: 213600.0 },
    { ds: '2026-06', forecast: 196500.0, lower_95: 169000.0, upper_95: 224000.0 },
  ],
};

export const MOCK_SIMULATION: WhatIfSimulationResult = {
  scenario_name: 'Strategic Pricing & Marketing Reallocation',
  target_metric: 'revenue',
  baseline_outcome: 2671179.6,
  simulated_outcome: 2844806.27,
  delta_value: 173626.67,
  delta_pct: 6.5,
  risk_level: 'Low',
  formula_explanation: 'Elasticity model e = -1.24 applied to pricing delta (+5%) with marketing multiplier ROI = 2.85x.',
  executive_recommendation: 'Net revenue and gross margin expand simultaneously under conservative demand assumptions. Recommended for Q3 rollout.',
  factors: [
    { variable_name: 'price', display_name: 'Average Unit Price', baseline_value: 100, adjusted_value: 105, percentage_change: 5, elasticity_coefficient: -1.24 },
    { variable_name: 'marketing', display_name: 'Marketing Ad Spend', baseline_value: 100, adjusted_value: 110, percentage_change: 10, elasticity_coefficient: 2.85 },
    { variable_name: 'discount', display_name: 'Customer Discount Rate', baseline_value: 15, adjusted_value: 13, percentage_change: -13.3, elasticity_coefficient: -0.68 },
  ],
};

export const MOCK_REPORTS: Record<string, AnalyticalReportOutput> = {
  default: {
    session_id: 'session_demo',
    question: 'Which regions generated the most revenue?',
    status: 'success',
    direct_answer:
      'The West region led all territories with $878,807.79 in total revenue (32.9% share of business), followed by East ($731,303.25), Central ($581,790.04), and South ($479,278.52). Total cumulative sales across all four regions reached $2,671,179.60 with $799,008.10 in net profit.',
    sql_query:
      'SELECT region, ROUND(SUM(sales), 2) AS total_revenue, ROUND(SUM(profit), 2) AS total_profit, COUNT(order_id) AS order_volume FROM orders GROUP BY region ORDER BY total_revenue DESC;',
    sql_explanation:
      'Aggregated total sales, net profit, and order count from the orders table grouped by region, ordered by total revenue descending.',
    confidence_level: 'High',
    cached_hit: false,
    total_duration_ms: 74.7,
    active_filters: {},
    key_metrics: [
      { label: 'West Region Sales', value: '$878,807.79', numeric_value: 878807.79, delta: '+14.2% YoY', trend: 'up' },
      { label: 'East Region Sales', value: '$731,303.25', numeric_value: 731303.25, delta: '+9.8% YoY', trend: 'up' },
      { label: 'Total Enterprise Revenue', value: '$2,671,179.60', numeric_value: 2671179.6, delta: '+12.4% YoY', trend: 'up' },
      { label: 'Overall Profit Margin', value: '29.9%', numeric_value: 29.9, delta: '+1.5% margin', trend: 'up' },
    ],
    insights: [
      {
        title: 'West Region Revenue Driver',
        description: 'West generated $878.8K in gross sales, outperforming the lowest region (South: $479.3K) by 83.4%.',
        supporting_metric: '$878,807.79 (32.9% share)',
        severity: 'positive',
      },
      {
        title: 'Central Region Margin Resilience',
        description: 'Central converted $581.8K of revenue into $171.9K net profit, demonstrating stable 29.5% margins.',
        supporting_metric: '$171,887.54 profit',
        severity: 'info',
      },
      {
        title: 'South Region Expansion Window',
        description: 'South represents only 17.9% of company revenue despite having similar corporate customer density.',
        supporting_metric: '$479,278.52',
        severity: 'warning',
      },
    ],
    anomalies: [],
    recommendations: [
      'Scale digital acquisition campaigns in West and East to protect high-margin market leadership.',
      'Conduct pricing and channel review in South to increase average order values from $1.4K to company average $2.2K.',
      'Reallocate underutilized marketing budget toward Central corporate accounts during Q3 peak procurement periods.',
    ],
    visualization: {
      chart_type: 'bar',
      title: 'Total Revenue by Geographic Region',
      subtitle: 'Comparative revenue performance across West, East, Central, and South territories (2024-2025)',
      x_axis_key: 'region',
      x_axis_label: 'Region',
      y_axis_label: 'Revenue ($ USD)',
      series: [
        { data_key: 'total_revenue', name: 'Revenue ($)', color: '#3b82f6' },
        { data_key: 'total_profit', name: 'Profit ($)', color: '#10b981' },
      ],
      chart_data: [
        { region: 'West', total_revenue: 878807.79, total_profit: 268141.79, order_volume: 382 },
        { region: 'East', total_revenue: 731303.25, total_profit: 214611.75, order_volume: 341 },
        { region: 'Central', total_revenue: 581790.04, total_profit: 171887.54, order_volume: 268 },
        { region: 'South', total_revenue: 479278.52, total_profit: 144367.02, order_volume: 209 },
      ],
      selection_rationale: 'Bar chart chosen for discrete cross-categorical comparison of regional sales and profits.',
      recommend_table_only: false,
    },
    execution: {
      status: 'success',
      columns: ['region', 'total_revenue', 'total_profit', 'order_volume'],
      column_types: { region: 'string', total_revenue: 'float', total_profit: 'float', order_volume: 'integer' },
      rows: [
        { region: 'West', total_revenue: 878807.79, total_profit: 268141.79, order_volume: 382 },
        { region: 'East', total_revenue: 731303.25, total_profit: 214611.75, order_volume: 341 },
        { region: 'Central', total_revenue: 581790.04, total_profit: 171887.54, order_volume: 268 },
        { region: 'South', total_revenue: 479278.52, total_profit: 144367.02, order_volume: 209 },
      ],
      row_count: 4,
      truncated: false,
      execution_time_ms: 12.4,
    },
    agent_trace: [
      { agent_name: 'Query Understanding Agent', stage_label: 'Intent Classification', status: 'completed', duration_ms: 8.2, summary: 'Intent: ranking | Metrics: [sales, profit] | Dimension: [region]' },
      { agent_name: 'Data Discovery Agent', stage_label: 'Schema Verification', status: 'completed', duration_ms: 4.1, summary: 'Table: orders | Columns resolved: region, sales, profit, order_id' },
      { agent_name: 'Text-to-SQL Agent', stage_label: 'SQL Generation', status: 'completed', duration_ms: 18.5, summary: 'Synthesized aggregate SQL query with DESC order' },
      { agent_name: 'SQL Validation & Security Agent', stage_label: 'Security & EXPLAIN', status: 'completed', duration_ms: 3.2, summary: 'EXPLAIN QUERY PLAN verified. 0 security violations.' },
      { agent_name: 'Query Execution Agent', stage_label: 'Read-Only SQLite', status: 'completed', duration_ms: 6.4, summary: 'Executed on SQLite (?mode=ro + PRAGMA query_only=ON). 4 rows returned.' },
      { agent_name: 'Data Analysis & Insights Agent', stage_label: 'Statistical Analysis', status: 'completed', duration_ms: 7.9, summary: 'Computed shares, margins, and regional variances.' },
      { agent_name: 'Visualization Agent', stage_label: 'Recharts Configuration', status: 'completed', duration_ms: 2.1, summary: 'Configured comparative Bar Chart with Dual Series.' },
      { agent_name: 'Response & Reporting Agent', stage_label: 'Executive Synthesis', status: 'completed', duration_ms: 14.3, summary: 'Synthesized executive narrative, KPIs, and recommendations.' },
    ],
    forecast: MOCK_FORECAST,
    simulation: MOCK_SIMULATION,
    data_limitations: [
      'Data reflects historical records from 2024-01-01 through 2025-12-31.',
      'Profit margins exclude corporate overhead and post-sale warranty costs.',
    ],
  },
};
