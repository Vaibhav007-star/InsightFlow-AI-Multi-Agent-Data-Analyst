import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ComposedChart,
  Line,
} from 'recharts';
import { TrendingUp, DollarSign, Layers, Award, Loader2 } from 'lucide-react';
import { AnalyticalReportOutput, SchemaDiscoveryOutput } from '../types/analytics';
import { fetchDatasetOverview } from '../services/api';
import { formatMetricValue } from './ChartRenderer';
import { PinnedDashboard } from './PinnedDashboard';

const COLORS = ['#4f46e5', '#0ea5e9', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6'];

interface ExecutiveDashboardProps {
  datasetId: string;
  schema: SchemaDiscoveryOutput | null;
  pinnedReports: AnalyticalReportOutput[];
  onUnpin: (question: string) => void;
  onExportReport: (question: string, datasetId: string) => void;
  onAskQuestion: (question: string) => void;
}

const OverviewTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload || !payload.length) return null;
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white/95 dark:bg-slate-900/95 backdrop-blur-md px-3.5 py-2.5 shadow-xl text-xs">
      {label !== undefined && (
        <div className="font-semibold text-slate-900 dark:text-white mb-1 pb-1 border-b border-slate-100 dark:border-slate-800">
          {String(label)}
        </div>
      )}
      <div className="space-y-1">
        {payload.map((entry: any, idx: number) => (
          <div key={idx} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: entry.color || COLORS[idx % COLORS.length] }} />
              {entry.name}:
            </span>
            <span className="font-mono font-semibold text-slate-900 dark:text-white">
              {formatMetricValue(entry.value, String(entry.dataKey || entry.name || ''))}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

export const ExecutiveDashboard: React.FC<ExecutiveDashboardProps> = ({
  datasetId,
  schema,
  pinnedReports,
  onUnpin,
  onExportReport,
  onAskQuestion,
}) => {
  const [overview, setOverview] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const data = await fetchDatasetOverview(datasetId);
        if (!cancelled) setOverview(data);
      } catch (err: any) {
        if (!cancelled) setError(err.message || 'Failed to load live dashboard');
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [datasetId]);

  const toneStyles: Record<string, string> = {
    indigo: 'border-l-indigo-500 text-indigo-600 dark:text-indigo-400',
    emerald: 'border-l-emerald-500 text-emerald-600 dark:text-emerald-400',
    sky: 'border-l-sky-500 text-sky-600 dark:text-sky-400',
    amber: 'border-l-amber-500 text-amber-600 dark:text-amber-400',
  };

  return (
    <div className="space-y-6">
      {loading && (
        <div className="flex items-center justify-center h-48 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-xs text-slate-500 gap-2">
          <Loader2 className="w-4 h-4 animate-spin text-indigo-600" />
          <span>Computing live SQL aggregations for {schema?.dataset_name || datasetId}...</span>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/50 border border-amber-200 dark:border-amber-900 text-xs text-amber-800 dark:text-amber-300">
          {error}
        </div>
      )}

      {!loading && overview && (
        <>
          {/* Live Executive KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {(overview.kpis || []).map((kpi: any, idx: number) => (
              <div
                key={idx}
                className={`p-4 rounded-xl border border-slate-200 dark:border-slate-800 border-l-4 ${
                  toneStyles[kpi.tone] || toneStyles.indigo
                } bg-white dark:bg-slate-900 shadow-sm`}
              >
                <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{kpi.label}</div>
                <div className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{kpi.value}</div>
                {kpi.sub && <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-1">{kpi.sub}</div>}
              </div>
            ))}
          </div>

          {/* Primary Charts Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Time-Series Trend */}
            {overview.time_trend && overview.time_trend.length > 0 && (
              <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      <TrendingUp className="w-4 h-4 text-indigo-500" />
                      Performance Trajectory Over Time
                    </h3>
                    <p className="text-xs text-slate-500">Live SQL time-series aggregation ({overview.time_trend.length} periods)</p>
                  </div>
                </div>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={overview.time_trend} margin={{ top: 10, right: 16, left: 8, bottom: 5 }}>
                      <defs>
                        {(overview.time_series || []).map((s: any, idx: number) => (
                          <linearGradient key={s.data_key} id={`exec-grad-${idx}`} x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor={s.color || COLORS[idx]} stopOpacity={0.35} />
                            <stop offset="95%" stopColor={s.color || COLORS[idx]} stopOpacity={0.02} />
                          </linearGradient>
                        ))}
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                      <XAxis dataKey={overview.time_key} tick={{ fontSize: 11, fill: '#64748b' }} />
                      <YAxis
                        tick={{ fontSize: 11, fill: '#64748b' }}
                        tickFormatter={(v) => formatMetricValue(v, overview.time_series?.[0]?.data_key || 'sales')}
                      />
                      <Tooltip content={<OverviewTooltip />} />
                      <Legend />
                      {(overview.time_series || []).map((s: any, idx: number) => (
                        <Area
                          key={s.data_key}
                          type="monotone"
                          dataKey={s.data_key}
                          name={s.name}
                          stroke={s.color || COLORS[idx]}
                          strokeWidth={2.5}
                          fill={`url(#exec-grad-${idx})`}
                        />
                      ))}
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* Regional Performance & Margin Composed Chart */}
            {overview.regional_breakdown && overview.regional_breakdown.length > 0 && (
              <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      <DollarSign className="w-4 h-4 text-emerald-500" />
                      Regional Revenue, Profit & Margin %
                    </h3>
                    <p className="text-xs text-slate-500">Dual-axis comparison across territories</p>
                  </div>
                </div>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={overview.regional_breakdown} margin={{ top: 10, right: 16, left: 8, bottom: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                      <XAxis dataKey="region" tick={{ fontSize: 11, fill: '#64748b' }} />
                      <YAxis
                        yAxisId="left"
                        tick={{ fontSize: 11, fill: '#64748b' }}
                        tickFormatter={(v) => formatMetricValue(v, 'sales')}
                      />
                      <YAxis
                        yAxisId="right"
                        orientation="right"
                        tick={{ fontSize: 11, fill: '#f59e0b' }}
                        tickFormatter={(v) => `${v}%`}
                      />
                      <Tooltip content={<OverviewTooltip />} />
                      <Legend />
                      <Bar yAxisId="left" dataKey="sales" name="Revenue ($)" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                      <Bar yAxisId="left" dataKey="profit" name="Net Profit ($)" fill="#10b981" radius={[6, 6, 0, 0]} />
                      <Line yAxisId="right" type="monotone" dataKey="margin_pct" name="Margin %" stroke="#f59e0b" strokeWidth={2.5} dot={{ r: 4 }} />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* Category Share Donut */}
            {overview.category_breakdown && overview.category_breakdown.length > 0 && (
              <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      <Layers className="w-4 h-4 text-sky-500" />
                      Segment / Category Share Breakdown
                    </h3>
                    <p className="text-xs text-slate-500">Part-to-whole contribution</p>
                  </div>
                </div>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={overview.category_breakdown}
                        dataKey="sales"
                        nameKey="category"
                        cx="50%"
                        cy="50%"
                        innerRadius={60}
                        outerRadius={105}
                        paddingAngle={3}
                        label={({ category, percent }) => `${String(category).slice(0, 14)} ${(percent * 100).toFixed(0)}%`}
                      >
                        {overview.category_breakdown.map((_: any, idx: number) => (
                          <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip content={<OverviewTooltip />} />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* Sub-Category Top 10 Horizontal Bar OR Marketing ROAS */}
            {(overview.marketing_roas?.length > 0 || overview.subcat_breakdown?.length > 0) && (
              <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                      <Award className="w-4 h-4 text-amber-500" />
                      {overview.subcat_breakdown?.length > 0
                        ? 'Top Sub-Categories by Revenue & Profit'
                        : 'Marketing Ad Spend vs Attributed Revenue'}
                    </h3>
                    <p className="text-xs text-slate-500">Granular performance drivers</p>
                  </div>
                </div>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    {overview.subcat_breakdown?.length > 0 ? (
                      <BarChart
                        data={overview.subcat_breakdown}
                        layout="vertical"
                        margin={{ top: 5, right: 20, left: 85, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                        <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} tickFormatter={(v) => formatMetricValue(v, 'sales')} />
                        <YAxis dataKey="sub_category" type="category" tick={{ fontSize: 11, fill: '#64748b' }} width={90} />
                        <Tooltip content={<OverviewTooltip />} />
                        <Legend />
                        <Bar dataKey="sales" name="Revenue ($)" fill="#4f46e5" radius={[0, 5, 5, 0]} />
                        <Bar dataKey="profit" name="Profit ($)" fill="#10b981" radius={[0, 5, 5, 0]} />
                      </BarChart>
                    ) : (
                      <BarChart data={overview.marketing_roas} margin={{ top: 10, right: 20, left: 10, bottom: 5 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                        <XAxis dataKey="region" tick={{ fontSize: 11, fill: '#64748b' }} />
                        <YAxis tick={{ fontSize: 11, fill: '#64748b' }} tickFormatter={(v) => formatMetricValue(v, 'sales')} />
                        <Tooltip content={<OverviewTooltip />} />
                        <Legend />
                        <Bar dataKey="ad_spend" name="Ad Spend ($)" fill="#f59e0b" radius={[5, 5, 0, 0]} />
                        <Bar dataKey="attributed_revenue" name="Attributed Revenue ($)" fill="#4f46e5" radius={[5, 5, 0, 0]} />
                      </BarChart>
                    )}
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>

          {/* Top Performers Table */}
          {overview.top_performers && overview.top_performers.length > 0 && (
            <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">Top Performing Records / Products</h3>
                  <p className="text-xs text-slate-500">Direct SQL query sample from active dataset</p>
                </div>
                <button
                  onClick={() => onAskQuestion('Which products have the highest profit margins?')}
                  className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                >
                  Deep-Dive in AI Analyst →
                </button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                      {Object.keys(overview.top_performers[0]).map((col) => (
                        <th key={col} className="py-2 px-3 font-semibold uppercase tracking-wider text-[11px]">
                          {col.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {overview.top_performers.map((row: any, rIdx: number) => (
                      <tr key={rIdx} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                        {Object.keys(overview.top_performers[0]).map((col) => (
                          <td key={col} className="py-2 px-3 font-mono text-slate-700 dark:text-slate-200">
                            {typeof row[col] === 'number' ? formatMetricValue(row[col], col) : String(row[col] ?? '')}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}

      {/* Pinned Executive Dashboard Canvas */}
      <div className="pt-4 border-t border-slate-200 dark:border-slate-800">
        <PinnedDashboard
          pinnedReports={pinnedReports}
          onUnpin={onUnpin}
          onExportReport={onExportReport}
        />
      </div>
    </div>
  );
};
