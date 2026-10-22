import React from 'react';
import { CheckCircle2, ShieldAlert, AlertCircle, Clock } from 'lucide-react';
import { AgentTraceStep } from '../types/analytics';

interface AgentPipelineProgressProps {
  trace: AgentTraceStep[];
  totalDurationMs: number;
  cachedHit?: boolean;
}

export const AgentPipelineProgress: React.FC<AgentPipelineProgressProps> = ({
  trace,
  totalDurationMs,
  cachedHit,
}) => {
  if (!trace || trace.length === 0) return null;

  return (
    <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <Clock className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
            Multi-Agent Execution Trace ({trace.length} Stages)
          </h3>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          {cachedHit && (
            <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 font-medium">
              Cached Result
            </span>
          )}
          <span>Total Pipeline: {totalDurationMs.toFixed(1)} ms</span>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        {trace.map((step, idx) => {
          const isBlocked = step.status === 'blocked';
          const isFailed = step.status === 'failed';
          return (
            <div
              key={`${step.agent_name}-${idx}`}
              className={`p-2.5 rounded-lg border text-xs ${
                isBlocked || isFailed
                  ? 'border-red-300 bg-red-50/70 dark:border-red-900 dark:bg-red-950/40'
                  : 'border-slate-200 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-800/40'
              }`}
            >
              <div className="flex items-center justify-between gap-1 font-semibold text-slate-800 dark:text-slate-200">
                <span className="truncate">{step.stage_label}</span>
                {isBlocked ? (
                  <ShieldAlert className="w-4 h-4 text-red-600 shrink-0" />
                ) : isFailed ? (
                  <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
                ) : (
                  <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                )}
              </div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                {step.agent_name} • {step.duration_ms.toFixed(1)} ms
              </div>
              <p className="text-[11px] text-slate-600 dark:text-slate-300 mt-1 line-clamp-2">
                {step.summary}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
};
