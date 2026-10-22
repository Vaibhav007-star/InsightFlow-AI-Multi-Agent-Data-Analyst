import React from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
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
import { VisualizationOutput } from '../types/analytics';

const COLORS = ['#4f46e5', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

interface ChartRendererProps {
  visualization: VisualizationOutput;
}

export const ChartRenderer: React.FC<ChartRendererProps> = ({ visualization }) => {
  const { chart_type, title, subtitle, x_axis_key, series, chart_data, selection_rationale } =
    visualization;

  if (!chart_data || chart_data.length === 0 || chart_type === 'table') {
    return (
      <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 text-xs text-slate-600 dark:text-slate-400">
        <span className="font-semibold">Visualization Agent Note:</span> {selection_rationale}
      </div>
    );
  }

  return (
    <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">{title}</h3>
          {subtitle && <p className="text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>}
        </div>
        <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
          Chart: {chart_type.replace('_', ' ').toUpperCase()}
        </span>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {chart_type === 'line' ? (
            <LineChart data={chart_data} margin={{ top: 10, right: 24, left: 12, bottom: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.4} />
              <XAxis dataKey={x_axis_key} tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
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
                />
              ))}
            </LineChart>
          ) : chart_type === 'horizontal_bar' ? (
            <BarChart
              data={chart_data}
              layout="vertical"
              margin={{ top: 10, right: 24, left: 90, bottom: 10 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.4} />
              <XAxis type="number" tick={{ fontSize: 12 }} />
              <YAxis dataKey={x_axis_key} type="category" tick={{ fontSize: 11 }} width={130} />
              <Tooltip />
              <Legend />
              {series.map((s, idx) => (
                <Bar
                  key={s.data_key}
                  dataKey={s.data_key}
                  name={s.name}
                  fill={s.color || COLORS[idx % COLORS.length]}
                  radius={[0, 4, 4, 0]}
                />
              ))}
            </BarChart>
          ) : chart_type === 'pie' ? (
            <PieChart>
              <Pie
                data={chart_data}
                dataKey={series[0]?.data_key || 'value'}
                nameKey={x_axis_key}
                cx="50%"
                cy="50%"
                outerRadius={110}
                innerRadius={55}
                label
              >
                {chart_data.map((_, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          ) : chart_type === 'scatter' ? (
            <ScatterChart margin={{ top: 10, right: 24, left: 12, bottom: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.4} />
              <XAxis
                type="number"
                dataKey={x_axis_key}
                name={x_axis_key}
                tick={{ fontSize: 12 }}
              />
              <YAxis
                type="number"
                dataKey={series[0]?.data_key}
                name={series[0]?.name}
                tick={{ fontSize: 12 }}
              />
              <Tooltip cursor={{ strokeDasharray: '3 3' }} />
              <Legend />
              <Scatter
                name={series[0]?.name || 'Observation'}
                data={chart_data}
                fill={COLORS[0]}
              />
            </ScatterChart>
          ) : (
            <BarChart data={chart_data} margin={{ top: 10, right: 24, left: 12, bottom: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.4} />
              <XAxis dataKey={x_axis_key} tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              {series.map((s, idx) => (
                <Bar
                  key={s.data_key}
                  dataKey={s.data_key}
                  name={s.name}
                  fill={s.color || COLORS[idx % COLORS.length]}
                  radius={[4, 4, 0, 0]}
                />
              ))}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>

      <p className="mt-3 text-xs text-slate-500 dark:text-slate-400 border-t border-slate-100 dark:border-slate-800 pt-2">
        <span className="font-medium">Chart Encoding Rationale:</span> {selection_rationale}
      </p>
    </div>
  );
};
