import {
  AnalyticalReportOutput,
  DatasetItem,
  ForecastResult,
  SchemaDiscoveryOutput,
  WhatIfSimulationResult,
} from '../types/analytics';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error('Backend health check failed');
  return res.json();
}

export async function fetchDatasets(): Promise<DatasetItem[]> {
  const res = await fetch(`${API_BASE}/datasets`);
  if (!res.ok) throw new Error('Failed to fetch datasets');
  const data = await res.json();
  return data.datasets;
}

export async function fetchDatasetSchema(datasetId: string): Promise<SchemaDiscoveryOutput> {
  const res = await fetch(`${API_BASE}/datasets/${encodeURIComponent(datasetId)}/schema`);
  if (!res.ok) throw new Error(`Failed to load schema for ${datasetId}`);
  return res.json();
}

export async function uploadDatasetFile(file: File): Promise<{ dataset: DatasetItem; schema: SchemaDiscoveryOutput }> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${API_BASE}/datasets/upload`, {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(err.detail || 'Upload failed');
  }
  return res.json();
}

export async function askQuestion(params: {
  question: string;
  dataset_id: string;
  session_id: string;
  reset_context?: boolean;
  local_only?: boolean;
}): Promise<AnalyticalReportOutput> {
  const res = await fetch(`${API_BASE}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Query failed' }));
    throw new Error(err.detail || 'Query failed');
  }
  return res.json();
}

export async function resetSessionContext(sessionId: string): Promise<void> {
  await fetch(`${API_BASE}/sessions/${encodeURIComponent(sessionId)}/reset`, {
    method: 'POST',
  });
}

export async function fetchHistory(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/history`);
  if (!res.ok) return [];
  const data = await res.json();
  return data.history || [];
}

export async function fetchSavedAnalyses(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/saved-analyses`);
  if (!res.ok) return [];
  const data = await res.json();
  return data.saved_analyses || [];
}

export async function saveAnalysis(payload: {
  title: string;
  question: string;
  dataset_id: string;
  sql_query: string;
  direct_answer: string;
  chart_type: string;
  notes?: string;
}) {
  const res = await fetch(`${API_BASE}/saved-analyses`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error('Failed to save analysis');
  return res.json();
}

export async function deleteSavedAnalysis(id: string) {
  await fetch(`${API_BASE}/saved-analyses/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  });
}

export async function fetchObservability() {
  const res = await fetch(`${API_BASE}/observability`);
  if (!res.ok) throw new Error('Failed to load observability');
  return res.json();
}

export async function runEvaluationSuite(datasetId: string = 'kaggle_superstore') {
  const res = await fetch(`${API_BASE}/evaluate?dataset_id=${encodeURIComponent(datasetId)}`, {
    method: 'POST',
  });
  if (!res.ok) throw new Error('Evaluation suite failed');
  return res.json();
}

export async function fetchForecast(params: {
  dataset_id: string;
  metric?: string;
  time_dimension?: string;
  periods_ahead?: number;
}): Promise<ForecastResult> {
  const res = await fetch(`${API_BASE}/analytics/forecast`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      dataset_id: params.dataset_id,
      metric: params.metric || 'sales',
      time_dimension: params.time_dimension || 'order_month',
      periods_ahead: params.periods_ahead || 6,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Forecast failed' }));
    throw new Error(err.detail || 'Forecast generation failed');
  }
  return res.json();
}

export async function fetchSimulation(params: {
  dataset_id: string;
  price_change_pct: number;
  marketing_change_pct: number;
  discount_change_pct: number;
}): Promise<WhatIfSimulationResult> {
  const res = await fetch(`${API_BASE}/analytics/simulate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Simulation failed' }));
    throw new Error(err.detail || 'Simulation execution failed');
  }
  return res.json();
}

export async function downloadExecutiveReport(question: string, datasetId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/export/report`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, dataset_id: datasetId }),
  });
  if (!res.ok) throw new Error('Failed to generate report');
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `Executive_Briefing_${datasetId}.html`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}
