import React from 'react';
import { Pin, Trash2, Download, BarChart2 } from 'lucide-react';
import { AnalyticalReportOutput } from '../types/analytics';
import { ChartRenderer } from './ChartRenderer';

interface PinnedDashboardProps {
  pinnedReports: AnalyticalReportOutput[];
  onUnpin: (question: string) => void;
  onExportReport: (question: string, datasetId: string) => void;
}

export const PinnedDashboard: React.FC<PinnedDashboardProps> = ({
  pinnedReports,
  onUnpin,
  onExportReport,
}) => {
  if (pinnedReports.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-64 p-8 text-center bg-slate-50 dark:bg-slate-900/40 border border-dashed border-slate-300 dark:border-slate-800 rounded-xl">
        <div className="p-3 bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 rounded-xl mb-3">
          <Pin className="w-6 h-6" />
        </div>
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">No Pinned Insights Yet</h3>
        <p className="text-xs text-slate-500 dark:text-slate-400 max-w-sm mt-1">
          Click <span className="text-indigo-600 dark:text-indigo-400 font-semibold">"Pin to Dashboard"</span> on any analysis in the Ask tab to pin custom charts here.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <BarChart2 className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
            Pinned Insights Canvas ({pinnedReports.length} Pinned)
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">Persistent custom visualizations saved to local storage</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {pinnedReports.map((report, idx) => (
          <div
            key={idx}
            className="bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm flex flex-col justify-between space-y-4"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-500/10 px-2 py-0.5 rounded-full">
                  Pinned #{idx + 1}
                </span>
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white mt-1.5 line-clamp-2">
                  {report.question}
                </h3>
              </div>
              <div className="flex items-center gap-1.5 shrink-0">
                <button
                  onClick={() => onExportReport(report.question, report.session_id || 'kaggle_superstore')}
                  title="Export Executive Dossier"
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition"
                >
                  <Download className="w-4 h-4" />
                </button>
                <button
                  onClick={() => onUnpin(report.question)}
                  title="Unpin from Dashboard"
                  className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed bg-slate-50 dark:bg-slate-800/40 p-3 rounded-lg border border-slate-200 dark:border-slate-800">
              {report.direct_answer}
            </p>

            {report.key_metrics && report.key_metrics.length > 0 && (
              <div className="grid grid-cols-2 gap-3">
                {report.key_metrics.slice(0, 2).map((kpi, kIdx) => (
                  <div key={kIdx} className="bg-slate-50 dark:bg-slate-800/60 p-2.5 rounded-lg border border-slate-200 dark:border-slate-700/50">
                    <span className="text-[11px] text-slate-500 dark:text-slate-400 block">{kpi.label}</span>
                    <span className="text-base font-bold text-slate-900 dark:text-white mt-0.5 block">{kpi.value}</span>
                  </div>
                ))}
              </div>
            )}

            {report.visualization && (
              <div className="pt-2">
                <ChartRenderer visualization={report.visualization} />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
