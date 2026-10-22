import React from 'react';
import { SchemaDiscoveryOutput } from '../types/analytics';

interface DataQualityPanelProps {
  schema: SchemaDiscoveryOutput | null;
}

export const DataQualityPanel: React.FC<DataQualityPanelProps> = ({ schema }) => {
  if (!schema) return null;

  return (
    <div className="space-y-6">
      <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">{schema.dataset_name}</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Dataset ID: <code className="font-mono">{schema.dataset_id}</code> • Dialect:{' '}
            <span className="uppercase">{schema.dialect}</span> • {schema.tables.length} Table(s) •{' '}
            {schema.relationships.length} Foreign Key Relationship(s)
          </p>
        </div>
        <div className="px-4 py-2 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-900 text-right">
          <div className="text-xs text-emerald-700 dark:text-emerald-300 font-medium">
            Data Quality Score
          </div>
          <div className="text-xl font-bold text-emerald-700 dark:text-emerald-300">
            {schema.overall_quality_score}%
          </div>
        </div>
      </div>

      {schema.relationships.length > 0 && (
        <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2.5">
            Discovered Relational Foreign Keys
          </h3>
          <div className="flex flex-wrap gap-2">
            {schema.relationships.map((rel, idx) => (
              <span
                key={idx}
                className="px-3 py-1 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 font-mono text-xs"
              >
                {rel.from_table}.{rel.from_column} → {rel.to_table}.{rel.to_column}
              </span>
            ))}
          </div>
        </div>
      )}

      {schema.tables.map((tbl) => (
        <div
          key={tbl.table_name}
          className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm"
        >
          <div className="px-5 py-3.5 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="font-mono font-bold text-sm text-indigo-600 dark:text-indigo-400">
                {tbl.table_name}
              </span>
              <span className="ml-3 text-xs text-slate-500">
                {tbl.row_count.toLocaleString()} rows • {tbl.columns.length} columns •{' '}
                {tbl.duplicate_row_count} duplicates
              </span>
            </div>
            {tbl.primary_keys.length > 0 && (
              <span className="text-xs px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-700 font-mono">
                PK: {tbl.primary_keys.join(', ')}
              </span>
            )}
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <th className="py-2.5 px-4">Column</th>
                  <th className="py-2.5 px-4">Type</th>
                  <th className="py-2.5 px-4">Semantic Role</th>
                  <th className="py-2.5 px-4 text-right">Distinct</th>
                  <th className="py-2.5 px-4 text-right">Missing %</th>
                  <th className="py-2.5 px-4">Range / Mean</th>
                  <th className="py-2.5 px-4">Sample Values</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {tbl.columns.map((c) => (
                  <tr key={c.name} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                    <td className="py-2 px-4 font-mono font-medium text-slate-900 dark:text-slate-100">
                      {c.name}
                    </td>
                    <td className="py-2 px-4 font-mono text-slate-500">{c.data_type}</td>
                    <td className="py-2 px-4">
                      <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                        {c.semantic_role}
                      </span>
                    </td>
                    <td className="py-2 px-4 text-right font-mono">{c.distinct_count}</td>
                    <td className="py-2 px-4 text-right font-mono">{c.missing_pct}%</td>
                    <td className="py-2 px-4 font-mono text-slate-500">
                      {c.mean_value !== null && c.mean_value !== undefined
                        ? `avg=${c.mean_value} (${c.min_value}..${c.max_value})`
                        : `${c.min_value ?? '-'} .. ${c.max_value ?? '-'}`}
                    </td>
                    <td className="py-2 px-4 text-slate-500 truncate max-w-xs">
                      {c.sample_values.slice(0, 3).join(', ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </div>
  );
};
