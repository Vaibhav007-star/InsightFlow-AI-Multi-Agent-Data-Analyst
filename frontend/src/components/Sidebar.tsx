import React from 'react';
import {
  BarChart3,
  Database,
  MessageSquareCode,
  History,
  BookmarkCheck,
  Activity,
  Settings,
  Sun,
  Moon,
} from 'lucide-react';

export type NavTab =
  | 'dashboard'
  | 'ask'
  | 'datasources'
  | 'history'
  | 'saved'
  | 'observability'
  | 'settings';

interface SidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  aiModeLabel: string;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  darkMode,
  onToggleDarkMode,
  aiModeLabel,
}) => {
  const navItems: { id: NavTab; label: string; icon: React.ReactNode }[] = [
    { id: 'ask', label: 'Ask Your Data', icon: <MessageSquareCode className="w-5 h-5" /> },
    { id: 'dashboard', label: 'Executive Overview', icon: <BarChart3 className="w-5 h-5" /> },
    { id: 'datasources', label: 'Data Sources & Schema', icon: <Database className="w-5 h-5" /> },
    { id: 'history', label: 'Query History', icon: <History className="w-5 h-5" /> },
    { id: 'saved', label: 'Saved Analyses', icon: <BookmarkCheck className="w-5 h-5" /> },
    { id: 'observability', label: 'Evaluation & Metrics', icon: <Activity className="w-5 h-5" /> },
    { id: 'settings', label: 'Security & AI Settings', icon: <Settings className="w-5 h-5" /> },
  ];

  return (
    <aside className="w-64 shrink-0 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-col justify-between min-h-screen">
      <div>
        <div className="p-5 border-b border-slate-200 dark:border-slate-800 flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-indigo-600 text-white flex items-center justify-center font-bold text-lg shadow-sm">
            IF
          </div>
          <div>
            <h1 className="font-bold text-slate-900 dark:text-white text-base leading-tight">
              InsightFlow AI
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              8-Agent Analytics Platform
            </p>
          </div>
        </div>

        <nav className="p-3 space-y-1" aria-label="Main Navigation">
          {navItems.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onSelectTab(item.id)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                    : 'text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800/60'
                }`}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-4 border-t border-slate-200 dark:border-slate-800 space-y-3">
        <div className="px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs">
          <div className="font-semibold text-slate-700 dark:text-slate-300">Engine Mode</div>
          <div className="text-indigo-600 dark:text-indigo-400 font-medium mt-0.5">{aiModeLabel}</div>
        </div>

        <button
          onClick={onToggleDarkMode}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          {darkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          <span>{darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}</span>
        </button>
      </div>
    </aside>
  );
};
