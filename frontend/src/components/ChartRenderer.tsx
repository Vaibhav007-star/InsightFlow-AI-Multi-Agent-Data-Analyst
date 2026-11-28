import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { BarChart3, LineChart as LineIcon, PieChart as PieIcon, AreaChart as AreaIcon, Table2, AlignLeft } from 'lucide-react';
import { VisualizationOutput } from '../types/analytics';

const COLORS = ['#4f46e5', '#0ea5e9', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6'];

interface ChartRendererProps {
  visualization: VisualizationOutput;
}

type RenderChartType = 'bar' | 'horizontal_bar' | 'line' | 'area' | 'pie' | 'scatter' | 'table';

function isCurrencyKey(key: string): boolean {
  const k = key.toLowerCase();
  return (
    k.includes('sales') ||
    k.includes('revenue') ||
    k.includes('profit') ||
    k.includes('spend') ||
    k.includes('price') ||
    k.includes('cost') ||
    k.includes('gdp') ||
    k.includes('close') ||
    k.includes('open') ||
    k.includes('high') ||
    k.includes('low') ||
    k.includes('value')
  ) && !k.includes('pct') && !k.includes('margin') && !k.includes('ratio') && !k.includes('roas');
}

function isPercentKey(key: string): boolean {
  const k = key.toLowerCase();
  return k.includes('pct') || k.includes('margin') || k.includes('rate') || k.includes('discount');
}

export function formatMetricValue(val: any, key = ''): string {
  if (val === null || val === undefined || val === '') return '-';
  const num = Number(val);
  if (Number.isNaN(num)) return String(val);

  if (isPercentKey(key)) {
    return `${num.toFixed(1)}%`;
  }
  const prefix = isCurrencyKey(key) ? '$' : '';
  const abs = Math.abs(num);
  if (abs >= 1_000_000_000) return `${prefix}${(num / 1_000_000_000).toFixed(2)}B`;
  if (abs >= 1_000_000) return `${prefix}${(num / 1_000_000).toFixed(2)}M`;
  if (abs >= 10_000) return `${prefix}${num.toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
  return `${prefix}${num.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
}

function formatAxisTick(val: any, key = ''): string {
  const num = Number(val);
  if (Number.isNaN(num)) return String(val);
  if (isPercentKey(key)) return `${num}%`;
  const prefix = isCurrencyKey(key) ? '$' : '';
  const abs = Math.abs(num);
  if (abs >= 1_000_000_000) return `${prefix}${(num / 1_000_000_000).toFixed(1)}B`;
  if (abs >= 1_000_000) return `${prefix}${(num / 1_000_000).toFixed(1)}M`;
  if (abs >= 1_000) return `${prefix}${(num / 1_000).toFixed(0)}K`;
  return `${prefix}${num}`;
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload || !payload.length) return null;
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white/95 dark:bg-slate-900/95 backdrop-blur-md px-3.5 py-2.5 shadow-xl text-xs">
      {label !== undefined && label !== '' && (
        <div className="font-semibold text-slate-900 dark:text-white mb-1.5 pb-1 border-b border-slate-100 dark:border-slate-800">
          {String(label)}
        </div>
      )}
      <div className="space-y-1">
        {payload.map((entry: any, idx: number) => (
          <div key={idx} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
              <span
                className="w-2.5 h-2.5 rounded-full inline-block"
                style={{ backgroundColor: entry.color || COLORS[idx % COLORS.length] }}
              />
              {entry.name || entry.dataKey}:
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

export const ChartRenderer: React.FC<ChartRendererProps> = ({ visualization }) => {
  const { chart_type, title, subtitle, x_axis_key, series, chart_data, selection_rationale } =
    visualization;

  const [activeType, setActiveType] = useState<RenderChartType>((chart_type as RenderChartType) || 'bar');

  useEffect(() => {
    setActiveType((chart_type as RenderChartType) || 'bar');
  }, [chart_type, title]);

  if (!chart_data || chart_data.length === 0 || chart_type === 'table') {
    return (
      <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 text-xs text-slate-600 dark:text-slate-400">
        <span className="font-semibold">Visualization Agent Note:</span> {selection_rationale}
      </div>
    );
  }

  const primarySeriesKey = series[0]?.data_key || 'value';
  const chartSwitchOptions: { type: RenderChartType; label: string; icon: React.ReactNode }[] = [
    { type: 'bar', label: 'Bar', icon: <BarChart3 className="w-3.5 h-3.5" /> },
    { type: 'horizontal_bar', label: 'H-Bar', icon: <AlignLeft className="w-3.5 h-3.5" /> },
    { type: 'area', label: 'Area', icon: <AreaIcon className="w-3.5 h-3.5" /> },
    { type: 'line', label: 'Line', icon: <LineIcon className="w-3.5 h-3.5" /> },
    { type: 'pie', label: 'Donut', icon: <PieIcon className="w-3.5 h-3.5" /> },
    { type: 'table', label: 'Table', icon: <Table2 className="w-3.5 h-3.5" /> },
  ];

  const pieTotal = chart_data.reduce((acc, row) => acc + (Number(row[primarySeriesKey]) || 0), 0);

  return (
    <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">{title}</h3>
          {subtitle && <p className="text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg bg-slate-100 dark:bg-slate-800 p-0.5 border border-slate-200 dark:border-slate-700">
            {chartSwitchOptions.map((opt) => (
              <button
                key={opt.type}
                type="button"
                onClick={() => setActiveType(opt.type)}
                title={`Switch to ${opt.label} view`}
                className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition ${
                  activeType === opt.type
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                {opt.icon}
                <span className="hidden sm:inline">{opt.label}</span>
              </button>
            ))}
          </div>
          <span className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
            AI Pick: {chart_type.replace('_', ' ').toUpperCase()}
          </span>
        </div>
      </div>

      {activeType === 'table' ? (
        <div className="overflow-x-auto max-h-80 rounded-lg border border-slate-200 dark:border-slate-800">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700">
                {Object.keys(chart_data[0]).map((col) => (
                  <th key={col} className="py-2 px-3 font-semibold text-slate-600 dark:text-slate-300">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {chart_data.map((row, idx) => (
                <tr key={idx} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  {Object.keys(chart_data[0]).map((col) => (
                    <td key={col} className="py-2 px-3 font-mono text-slate-700 dark:text-slate-200">
                      {typeof row[col] === 'number' ? formatMetricValue(row[col], col) : String(row[col] ?? '')}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            {activeType === 'area' ? (
              <AreaChart data={chart_data} margin={{ top: 10, right: 24, left: 12, bottom: 10 }}>
                <defs>
                  {series.map((s, idx) => {
                    const color = s.color || COLORS[idx % COLORS.length];
                    return (
                      <linearGradient key={s.data_key} id={`grad-${idx}`} x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor={color} stopOpacity={0.35} />
                        <stop offset="95%" stopColor={color} stopOpacity={0.02} />
                      </linearGradient>
                    );
                  })}
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                <XAxis dataKey={x_axis_key} tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => formatAxisTick(v, primarySeriesKey)}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend />
                {series.map((s, idx) => {
                  const color = s.color || COLORS[idx % COLORS.length];
                  return (
                    <Area
                      key={s.data_key}
                      type="monotone"
                      dataKey={s.data_key}
                      name={s.name}
                      stroke={color}
                      strokeWidth={2.5}
                      fill={`url(#grad-${idx})`}
                    />
                  );
                })}
              </AreaChart>
            ) : activeType === 'line' ? (
              <LineChart data={chart_data} margin={{ top: 10, right: 24, left: 12, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                <XAxis dataKey={x_axis_key} tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => formatAxisTick(v, primarySeriesKey)}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend />
                {series.map((s, idx) => (
                  <Line
                    key={s.data_key}
                    type="monotone"
                    dataKey={s.data_key}
                    name={s.name}
                    stroke={s.color || COLORS[idx % COLORS.length]}
                    strokeWidth={2.5}
                    dot={{ r: 3 }}
                    activeDot={{ r: 6 }}
                  />
                ))}
              </LineChart>
            ) : activeType === 'horizontal_bar' ? (
              <BarChart
                data={chart_data}
                layout="vertical"
                margin={{ top: 10, right: 24, left: 100, bottom: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                <XAxis
                  type="number"
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => formatAxisTick(v, primarySeriesKey)}
                />
                <YAxis dataKey={x_axis_key} type="category" tick={{ fontSize: 11, fill: '#64748b' }} width={140} />
                <Tooltip content={<CustomTooltip />} />
                <Legend />
                {series.map((s, idx) => (
                  <Bar
                    key={s.data_key}
                    dataKey={s.data_key}
                    name={s.name}
                    fill={s.color || COLORS[idx % COLORS.length]}
                    radius={[0, 6, 6, 0]}
                  />
                ))}
              </BarChart>
            ) : activeType === 'pie' ? (
              <PieChart>
                <Pie
                  data={chart_data.slice(0, 8)}
                  dataKey={primarySeriesKey}
                  nameKey={x_axis_key}
                  cx="50%"
                  cy="50%"
                  outerRadius={112}
                  innerRadius={58}
                  paddingAngle={2}
                  label={({ name, value }) => {
                    const pct = pieTotal > 0 ? ((Number(value) / pieTotal) * 100).toFixed(1) : '0';
                    return `${String(name).slice(0, 14)} (${pct}%)`;
                  }}
                >
                  {chart_data.slice(0, 8).map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
                <Legend />
              </PieChart>
            ) : activeType === 'scatter' ? (
              <ScatterChart margin={{ top: 10, right: 24, left: 12, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                <XAxis
                  type="number"
                  dataKey={x_axis_key}
                  name={x_axis_key}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => formatAxisTick(v, x_axis_key)}
                />
                <YAxis
                  type="number"
                  dataKey={primarySeriesKey}
                  name={series[0]?.name}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => formatAxisTick(v, primarySeriesKey)}
                />
                <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3' }} />
                <Legend />
                <Scatter name={series[0]?.name || 'Observation'} data={chart_data} fill={COLORS[0]} />
              </ScatterChart>
            ) : (
              <BarChart data={chart_data} margin={{ top: 10, right: 24, left: 12, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.25} />
                <XAxis dataKey={x_axis_key} tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => formatAxisTick(v, primarySeriesKey)}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend />
                {series.map((s, idx) => (
                  <Bar
                    key={s.data_key}
                    dataKey={s.data_key}
                    name={s.name}
                    fill={s.color || COLORS[idx % COLORS.length]}
                    radius={[6, 6, 0, 0]}
                  />
                ))}
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      )}

      <p className="mt-3 text-xs text-slate-500 dark:text-slate-400 border-t border-slate-100 dark:border-slate-800 pt-2">
        <span className="font-medium">Chart Encoding Rationale:</span> {selection_rationale}
      </p>
    </div>
  );
};
