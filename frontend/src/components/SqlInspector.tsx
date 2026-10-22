import React, { useState } from 'react';
import { Code2, ShieldCheck, ChevronDown, ChevronUp } from 'lucide-react';

interface SqlInspectorProps {
  sqlQuery: string;
  sqlExplanation: string;
  confidenceLevel: string;
  dataLimitations: string[];
}

export const SqlInspector: React.FC<SqlInspectorProps> = ({
  sqlQuery,
  sqlExplanation,
  confidenceLevel,
  dataLimitations,
}) => {
  const [expanded, setExpanded] = useState(true);

  if (!sqlQuery) return null;

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-5 py-3.5 flex items-center justify-between bg-slate-50 dark:bg-slate-800/60 text-left"
      >
        <div className="flex items-center gap-2.5">
          <Code2 className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
          <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">
            SQL Inspector & Methodology Verification
          </span>
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
            <ShieldCheck className="w-3.5 h-3.5" /> Read-Only Validated
          </span>
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-500">
          <span>Confidence: {confidenceLevel}</span>
          {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </div>
      </button>

      {expanded && (
        <div className="p-5 space-y-4">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
              Executed Read-Only SQL Query
            </div>
            <pre className="p-3.5 rounded-lg bg-slate-950 text-emerald-400 font-mono text-xs overflow-x-auto">
              <code>{sqlQuery}</code>
            </pre>
          </div>

          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1">
              Plain-English Query Explanation
            </div>
            <p className="text-sm text-slate-700 dark:text-slate-300">{sqlExplanation}</p>
          </div>

          {dataLimitations && dataLimitations.length > 0 && (
            <div className="p-3 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 text-xs text-amber-800 dark:text-amber-300">
              <span className="font-semibold">Scope & Limitations: </span>
              {dataLimitations.join(' ')}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
