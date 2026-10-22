import React, { useState, useEffect } from 'react';
import { X, TrendingUp, Calendar, Zap, AlertCircle } from 'lucide-react';
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts';
import { ForecastResult } from '../types/analytics';
import { fetchForecast } from '../services/api';

interface ForecastModalProps {
  datasetId: string;
  isOpen: boolean;
  onClose: () => void;
  initialForecast?: ForecastResult | null;
}

export const ForecastModal: React.FC<ForecastModalProps> = ({
  datasetId,
  isOpen,
  onClose,
  initialForecast,
}) => {
  const [metric, setMetric] = useState<'sales' | 'profit'>('sales');
  const [periodsAhead, setPeriodsAhead] = useState<number>(6);
  const [loading, setLoading] = useState<boolean>(false);
  const [forecast, setForecast] = useState<ForecastResult | null>(initialForecast || null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      loadForecast(metric, periodsAhead);
    }
  }, [isOpen, datasetId, metric, periodsAhead]);

  const loadForecast = async (m: string, p: number) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchForecast({
        dataset_id: datasetId,
        metric: m,
        time_dimension: 'order_month',
        periods_ahead: p,
      });
      setForecast(res);
    } catch (err: any) {
      setError(err.message || 'Failed to compute forecast');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto shadow-2xl flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-500/10 text-indigo-400 rounded-lg">
              <TrendingUp className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white">Predictive Time-Series Forecaster</h2>
              <p className="text-xs text-slate-400">Holt-Winters double exponential smoothing with 80% &amp; 95% confidence bands</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Controls */}
        <div className="p-6 border-b border-slate-800/80 bg-slate-900/50 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <label className="text-xs font-medium text-slate-300">Metric:</label>
            <div className="inline-flex rounded-lg bg-slate-800 p-0.5 border border-slate-700">
              <button
                onClick={() => setMetric('sales')}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
                  metric === 'sales' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Revenue (Sales)
              </button>
              <button
                onClick={() => setMetric('profit')}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
                  metric === 'profit' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Net Profit
              </button>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <label className="text-xs font-medium text-slate-300 flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-slate-400" />
              Horizon:
            </label>
            <div className="inline-flex rounded-lg bg-slate-800 p-0.5 border border-slate-700">
              {[3, 6, 12].map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriodsAhead(p)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-md transition ${
                    periodsAhead === p ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  +{p} Months
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {error && (
            <div className="flex items-center gap-2 p-3 bg-rose-500/10 border border-rose-500/20 text-rose-400 rounded-lg text-xs">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {error}
            </div>
          )}

          {loading ? (
            <div className="h-72 flex flex-col items-center justify-center gap-2 text-slate-400 text-sm">
              <Zap className="w-6 h-6 animate-pulse text-indigo-400" />
              <span>Fitting ensemble time-series models...</span>
            </div>
          ) : forecast ? (
            <>
              {/* Summary KPIs */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-3.5 rounded-lg bg-slate-800/60 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Trajectory Direction</div>
                  <div className="text-lg font-bold text-white capitalize mt-0.5 flex items-center gap-2">
                    <span className={forecast.trend_direction === 'upward' ? 'text-emerald-400' : 'text-amber-400'}>
                      ●
                    </span>
                    {forecast.trend_direction}
                  </div>
                </div>
                <div className="p-3.5 rounded-lg bg-slate-800/60 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Avg Periodic Growth Rate</div>
                  <div className="text-lg font-bold text-indigo-400 mt-0.5">
                    {forecast.growth_rate_pct > 0 ? `+${forecast.growth_rate_pct}%` : `${forecast.growth_rate_pct}%`}
                  </div>
                </div>
                <div className="p-3.5 rounded-lg bg-slate-800/60 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Confidence Rating</div>
                  <div className="text-lg font-bold text-emerald-400 mt-0.5">
                    {forecast.confidence_level} Level
                  </div>
                </div>
              </div>

              {/* Chart */}
              <div className="h-72 w-full pt-2">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={forecast.points} margin={{ top: 10, right: 20, bottom: 20, left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.6} />
                    <XAxis dataKey="ds" stroke="#94a3b8" fontSize={11} tickLine={false} />
                    <YAxis
                      stroke="#94a3b8"
                      fontSize={11}
                      tickLine={false}
                      tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                    />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
                      formatter={(val: any, name: string) => [
                        typeof val === 'number' ? `$${val.toLocaleString()}` : val,
                        name === 'actual' ? 'Historical Actual' : name === 'forecast' ? 'Model Forecast' : name,
                      ]}
                    />
                    <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                    <Area
                      type="monotone"
                      dataKey="upper_95"
                      stroke="none"
                      fill="#6366f1"
                      fillOpacity={0.12}
                      name="95% Confidence Band"
                    />
                    <Area
                      type="monotone"
                      dataKey="lower_95"
                      stroke="none"
                      fill="#0f172a"
                      fillOpacity={0.8}
                      legendType="none"
                    />
                    <Line
                      type="monotone"
                      dataKey="actual"
                      stroke="#38bdf8"
                      strokeWidth={2.5}
                      dot={{ r: 3, fill: '#38bdf8' }}
                      name="Historical"
                    />
                    <Line
                      type="monotone"
                      dataKey="forecast"
                      stroke="#10b981"
                      strokeWidth={2.5}
                      strokeDasharray="4 4"
                      dot={{ r: 3.5, fill: '#10b981' }}
                      name="Forecast"
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>

              {/* Narrative */}
              <div className="p-4 rounded-lg bg-slate-800/40 border border-slate-700/60 text-xs text-slate-300 leading-relaxed">
                <strong>Executive Summary:</strong> {forecast.summary}
              </div>
            </>
          ) : null}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-slate-800 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 text-xs font-medium rounded-lg bg-slate-800 text-slate-200 hover:bg-slate-700 transition"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

