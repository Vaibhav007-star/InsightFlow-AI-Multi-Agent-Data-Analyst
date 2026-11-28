import React, { useEffect, useState } from 'react';
import {
  Send,
  RotateCcw,
  Upload,
  BookmarkPlus,
  Download,
  Sparkles,
  AlertTriangle,
  CheckCircle,
  Play,
  Trash2,
  TrendingUp,
  Sliders,
  Pin,
  Mic,
  MicOff,
  FileText,
  Server,
  Wifi,
  WifiOff,
} from 'lucide-react';
import {
  AnalyticalReportOutput,
  DatasetItem,
  SchemaDiscoveryOutput,
} from './types/analytics';
import {
  askQuestion,
  deleteSavedAnalysis,
  downloadExecutiveReport,
  fetchDatasetSchema,
  fetchDatasets,
  fetchHealth,
  fetchHistory,
  fetchObservability,
  fetchSavedAnalyses,
  getApiBase,
  isDemoMode,
  resetSessionContext,
  runEvaluationSuite,
  saveAnalysis,
  setApiBase,
  setDemoMode,
  uploadDatasetFile,
} from './services/api';
import { NavTab, Sidebar } from './components/Sidebar';
import { AgentPipelineProgress } from './components/AgentPipelineProgress';
import { ChartRenderer } from './components/ChartRenderer';
import { SqlInspector } from './components/SqlInspector';
import { DataQualityPanel } from './components/DataQualityPanel';
import { ForecastModal } from './components/ForecastModal';
import { SimulationModal } from './components/SimulationModal';
import { PinnedDashboard } from './components/PinnedDashboard';
import { ExecutiveDashboard } from './components/ExecutiveDashboard';

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('ask');
  const [darkMode, setDarkMode] = useState(false);

  const [datasets, setDatasets] = useState<DatasetItem[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState('kaggle_superstore');
  const [schema, setSchema] = useState<SchemaDiscoveryOutput | null>(null);
  const [suggestedQuestions, setSuggestedQuestions] = useState<string[]>([]);
  const [aiStatus, setAiStatus] = useState<any>(null);

  const [sessionId, setSessionId] = useState('session_main');
  const [questionInput, setQuestionInput] = useState('');
  const [localOnlyMode, setLocalOnlyMode] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [notification, setNotification] = useState<string | null>(null);

  const [report, setReport] = useState<AnalyticalReportOutput | null>(null);
  const [tableSearch, setTableSearch] = useState('');

  const [historyList, setHistoryList] = useState<any[]>([]);
  const [savedList, setSavedList] = useState<any[]>([]);
  const [observability, setObservability] = useState<any>(null);
  const [evalResult, setEvalResult] = useState<any>(null);
  const [runningEval, setRunningEval] = useState(false);

  const [isForecastOpen, setIsForecastOpen] = useState(false);
  const [isSimulationOpen, setIsSimulationOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [pinnedReports, setPinnedReports] = useState<AnalyticalReportOutput[]>(() => {
    try {
      const saved = localStorage.getItem('insightflow_pinned_reports');
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem('insightflow_pinned_reports', JSON.stringify(pinnedReports));
    } catch (e) {
      console.error(e);
    }
  }, [pinnedReports]);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
  }, [darkMode]);

  const [isLiveConnected, setIsLiveConnected] = useState(false);
  const [customApiBase, setCustomApiBaseState] = useState(() => getApiBase());
  const [demoActive, setDemoActive] = useState(() => isDemoMode());
  const [testingConnection, setTestingConnection] = useState(false);

  useEffect(() => {
    async function init() {
      try {
        const [health, dsList] = await Promise.all([fetchHealth(), fetchDatasets()]);
        setSuggestedQuestions(health.suggested_questions || []);
        setAiStatus(health.ai_status);
        setDatasets(dsList);
        setIsLiveConnected(health.status === 'healthy' && !isDemoMode());
        if (dsList.length > 0) {
          const initialId = dsList[0].dataset_id;
          setSelectedDatasetId(initialId);
          const sc = await fetchDatasetSchema(initialId);
          setSchema(sc);
        }
        // Run initial default analytical query so the user lands on live data immediately
        const initialReport = await askQuestion({
          question: 'Which regions generated the most revenue?',
          dataset_id: 'kaggle_superstore',
          session_id: 'session_main',
        });
        setReport(initialReport);
      } catch (err: any) {
        setErrorBanner(err.message || 'Failed to initialize application');
      }
    }
    init();
  }, []);

  const handleTestConnection = async () => {
    setTestingConnection(true);
    setErrorBanner(null);
    try {
      setApiBase(customApiBase);
      setDemoMode(false);
      setDemoActive(false);
      const health = await fetchHealth();
      if (health.status === 'healthy') {
        setIsLiveConnected(true);
        setNotification('Backend connected successfully! All agents operational.');
        const dsList = await fetchDatasets();
        setDatasets(dsList);
      } else {
        setIsLiveConnected(false);
        setErrorBanner('Backend returned unexpected status.');
      }
    } catch (e: any) {
      setIsLiveConnected(false);
      setErrorBanner(`Connection test failed: ${e.message}`);
    } finally {
      setTestingConnection(false);
    }
  };

  const handleToggleDemo = () => {
    const next = !demoActive;
    setDemoActive(next);
    setDemoMode(next);
    setIsLiveConnected(!next);
    setNotification(next ? 'Switched to Interactive Demo Mode' : 'Switched to Live API Mode');
  };

  const DATASET_SUGGESTIONS: Record<string, string[]> = {
    real_us_superstore: [
      'What is our total sales and profit?',
      'Which regions generated the most sales?',
      'Show monthly sales trend over time.',
      'Which sub-categories have the highest profit?',
      'Compare sales by customer segment.',
    ],
    real_aapl_financials: [
      'Show monthly average aapl_close over time.',
      'What is the highest aapl_high and lowest aapl_low?',
      'Compare aapl_volume by direction.',
      'Show relationship between aapl_volume and aapl_close.',
    ],
    real_global_gapminder: [
      'Which continents have the highest average gdppercap?',
      'Show average lifeexp by year over time.',
      'Top 10 countries by total_gdp.',
      'Show relationship between gdppercap and lifeexp.',
    ],
  };

  const handleSelectDataset = async (datasetId: string) => {
    setSelectedDatasetId(datasetId);
    setErrorBanner(null);
    try {
      const sc = await fetchDatasetSchema(datasetId);
      setSchema(sc);
      if (DATASET_SUGGESTIONS[datasetId]) {
        setSuggestedQuestions(DATASET_SUGGESTIONS[datasetId]);
      }
      setNotification(`Switched active dataset to ${sc.dataset_name}`);
    } catch (err: any) {
      setErrorBanner(err.message);
    }
  };

  const handleAsk = async (qOverride?: string) => {
    const q = (qOverride ?? questionInput).trim();
    if (!q) return;
    setLoading(true);
    setErrorBanner(null);
    setNotification(null);
    try {
      const res = await askQuestion({
        question: q,
        dataset_id: selectedDatasetId,
        session_id: sessionId,
        local_only: localOnlyMode,
      });
      setReport(res);
      if (!qOverride) setQuestionInput('');
    } catch (err: any) {
      setErrorBanner(err.message || 'Failed to execute analytical workflow');
    } finally {
      setLoading(false);
    }
  };

  const handleNewSession = async () => {
    const newId = `session_${Date.now().toString().slice(-5)}`;
    await resetSessionContext(sessionId);
    setSessionId(newId);
    setReport(null);
    setNotification('Started a clean analytical session (cleared active conversation filters).');
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      const uploaded = await uploadDatasetFile(file);
      const updatedList = await fetchDatasets();
      setDatasets(updatedList);
      setSelectedDatasetId(uploaded.dataset.dataset_id);
      setSchema(uploaded.schema);
      setNotification(`Successfully ingested ${file.name} (${uploaded.schema.tables.length} table/sheet).`);
      setActiveTab('datasources');
    } catch (err: any) {
      setErrorBanner(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveCurrentAnalysis = async () => {
    if (!report) return;
    try {
      await saveAnalysis({
        title: report.question.slice(0, 60),
        question: report.question,
        dataset_id: selectedDatasetId,
        sql_query: report.sql_query,
        direct_answer: report.direct_answer,
        chart_type: report.visualization?.chart_type || 'table',
      });
      setNotification('Saved analysis to your workspace bookmarks.');
      const updated = await fetchSavedAnalyses();
      setSavedList(updated);
    } catch (err: any) {
      setErrorBanner(err.message);
    }
  };

  const handleExportCsv = () => {
    if (!report?.execution?.rows?.length) return;
    const cols = report.execution.columns;
    const csvLines = [
      cols.join(','),
      ...report.execution.rows.map((r) =>
        cols.map((c) => JSON.stringify(r[c] ?? '')).join(',')
      ),
    ];
    const blob = new Blob([csvLines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selectedDatasetId}_query_results.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleVoiceInput = () => {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert('Speech Recognition is not supported by your browser.');
      return;
    }
    if (isListening) return;

    try {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.lang = 'en-US';

      recognition.onstart = () => setIsListening(true);
      recognition.onend = () => setIsListening(false);
      recognition.onerror = () => setIsListening(false);
      recognition.onresult = (event: any) => {
        const transcript = event.results[0][0].transcript;
        setQuestionInput(transcript);
        handleAsk(transcript);
      };
      recognition.start();
    } catch {
      setIsListening(false);
    }
  };

  const handleTogglePinReport = (rep: AnalyticalReportOutput) => {
    setPinnedReports((prev) => {
      const exists = prev.some((p) => p.question === rep.question);
      if (exists) {
        return prev.filter((p) => p.question !== rep.question);
      }
      return [rep, ...prev];
    });
    setNotification('Analysis pinned to your Executive Canvas!');
    setTimeout(() => setNotification(null), 3000);
  };

  const handleUnpinReport = (q: string) => {
    setPinnedReports((prev) => prev.filter((p) => p.question !== q));
  };

  const isReportPinned = (q: string) => {
    return pinnedReports.some((p) => p.question === q);
  };

  const handleExportExecutiveDossier = async (q: string) => {
    try {
      await downloadExecutiveReport(q, selectedDatasetId);
      setNotification('Executive briefing dossier downloaded successfully!');
      setTimeout(() => setNotification(null), 3000);
    } catch (e: any) {
      setErrorBanner(e.message || 'Failed to download report');
    }
  };

  const handleRunEvaluation = async () => {
    setRunningEval(true);
    setErrorBanner(null);
    try {
      const res = await runEvaluationSuite(selectedDatasetId);
      setEvalResult(res);
      const obs = await fetchObservability();
      setObservability(obs);
    } catch (err: any) {
      setErrorBanner(err.message);
    } finally {
      setRunningEval(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'history') {
      fetchHistory().then(setHistoryList);
    } else if (activeTab === 'saved') {
      fetchSavedAnalyses().then(setSavedList);
    } else if (activeTab === 'observability') {
      fetchObservability().then(setObservability);
    }
  }, [activeTab]);

  const filteredRows =
    report?.execution?.rows?.filter((r) =>
      !tableSearch
        ? true
        : Object.values(r)
            .join(' ')
            .toLowerCase()
            .includes(tableSearch.toLowerCase())
    ) || [];

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode(!darkMode)}
        aiModeLabel={
          localOnlyMode
            ? 'Strict Local-Only Mode'
            : aiStatus?.active_mode === 'gemini_ai'
            ? `Gemini (${aiStatus.model})`
            : 'Deterministic Local SQL Engine'
        }
      />

      <main className="flex-1 p-6 lg:p-8 max-w-7xl mx-auto space-y-6 overflow-y-auto">
        {/* Top Header Bar */}
        <header className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-200 dark:border-slate-800">
          <div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">
              {activeTab === 'ask' && 'Ask Your Data — Multi-Agent NL2SQL Workspace'}
              {activeTab === 'dashboard' && 'Executive Dataset Overview'}
              {activeTab === 'datasources' && 'Data Sources, Upload & Schema Discovery'}
              {activeTab === 'history' && 'Audit & Query Execution History'}
              {activeTab === 'saved' && 'Saved Analytical Reports'}
              {activeTab === 'observability' && 'System Observability & Ground-Truth Evaluation'}
              {activeTab === 'settings' && 'Security Controls & Gemini AI Configuration'}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Active Dataset:{' '}
              <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                {schema?.dataset_name || selectedDatasetId}
              </span>{' '}
              • Session: <code className="font-mono">{sessionId}</code>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <select
              aria-label="Select Active Dataset"
              value={selectedDatasetId}
              onChange={(e) => handleSelectDataset(e.target.value)}
              className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-medium"
            >
              {datasets.map((d) => (
                <option key={d.dataset_id} value={d.dataset_id}>
                  {d.name}
                </option>
              ))}
            </select>

            <button
              onClick={() => setActiveTab('settings')}
              title="Click to configure backend connection settings"
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-semibold transition shadow-sm ${
                isLiveConnected
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800'
                  : 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800'
              }`}
            >
              <span className={`w-2 h-2 rounded-full ${isLiveConnected ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'}`} />
              <span>{isLiveConnected ? 'Live API Connected' : 'Interactive Demo Mode'}</span>
            </button>

            <button
              onClick={() => setIsForecastOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 text-xs font-semibold hover:bg-indigo-100 transition shadow-sm"
            >
              <TrendingUp className="w-3.5 h-3.5" />
              <span>Predictive Forecaster</span>
            </button>

            <button
              onClick={() => setIsSimulationOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs font-semibold hover:bg-emerald-100 transition shadow-sm"
            >
              <Sliders className="w-3.5 h-3.5" />
              <span>What-If Simulator</span>
            </button>

            <label className="cursor-pointer inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-slate-900 dark:bg-slate-800 text-white text-xs font-medium hover:bg-slate-800">
              <Upload className="w-3.5 h-3.5" />
              <span>Upload CSV / XLSX / DB</span>
              <input
                type="file"
                accept=".csv,.xlsx,.xls,.db,.sqlite"
                onChange={handleFileUpload}
                className="hidden"
              />
            </label>

            <button
              onClick={handleNewSession}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>New Session</span>
            </button>
          </div>
        </header>

        {errorBanner && (
          <div className="p-4 rounded-xl bg-red-50 dark:bg-red-950/60 border border-red-200 dark:border-red-900 text-xs text-red-700 dark:text-red-300 flex items-center gap-2.5">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{errorBanner}</span>
          </div>
        )}

        {notification && (
          <div className="p-3.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-900 text-xs text-emerald-800 dark:text-emerald-300 flex items-center gap-2">
            <CheckCircle className="w-4 h-4 shrink-0" />
            <span>{notification}</span>
          </div>
        )}

        {/* TAB 1: ASK YOUR DATA */}
        {activeTab === 'ask' && (
          <div className="space-y-6">
            {/* Natural Language Input Box */}
            <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm space-y-4">
              <div className="flex gap-3">
                <input
                  type="text"
                  value={questionInput}
                  onChange={(e) => setQuestionInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleAsk()}
                  placeholder="Ask a question in plain English (e.g., 'What were our top-performing products, forecast revenue for next 6 months, or what if price increases by 5%')..."
                  className="flex-1 px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
                <button
                  type="button"
                  onClick={handleVoiceInput}
                  title={isListening ? 'Listening... Speak now' : 'Voice Query (Web Speech)'}
                  className={`px-3.5 py-3 rounded-xl border transition ${
                    isListening
                      ? 'bg-rose-500 text-white border-rose-600 animate-pulse'
                      : 'border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-500 hover:text-slate-800 dark:hover:text-white'
                  }`}
                >
                  {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                </button>
                <button
                  onClick={() => handleAsk()}
                  disabled={loading}
                  className="px-5 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold text-sm inline-flex items-center gap-2 shadow-sm"
                >
                  <Send className="w-4 h-4" />
                  <span>{loading ? 'Analyzing...' : 'Analyze'}</span>
                </button>
              </div>

              {/* Suggested Questions */}
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-medium text-slate-400 flex items-center gap-1">
                  <Sparkles className="w-3.5 h-3.5 text-indigo-500" /> Suggested:
                </span>
                {suggestedQuestions.map((sq) => (
                  <button
                    key={sq}
                    onClick={() => handleAsk(sq)}
                    className="text-xs px-2.5 py-1 rounded-full bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 dark:bg-slate-800 dark:hover:bg-indigo-950 dark:text-slate-300 transition-colors"
                  >
                    {sq}
                  </button>
                ))}
              </div>

              {/* Active Follow-up Filter Pills */}
              {report && Object.keys(report.active_filters || {}).length > 0 && (
                <div className="flex items-center gap-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs">
                  <span className="font-semibold text-slate-500">Active Context Filters:</span>
                  {Object.entries(report.active_filters).map(([k, v]) => (
                    <span
                      key={k}
                      className="px-2 py-0.5 rounded bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 font-mono"
                    >
                      {k}: {String(v)}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {report && (
              <>
                <AgentPipelineProgress
                  trace={report.agent_trace}
                  totalDurationMs={report.total_duration_ms}
                  cachedHit={report.cached_hit}
                />

                {/* Direct Executive Answer Card */}
                <div
                  className={`p-5 rounded-xl border shadow-sm ${
                    report.status === 'security_blocked'
                      ? 'border-red-300 bg-red-50/80 dark:border-red-900 dark:bg-red-950/50'
                      : report.status === 'unanswerable' || report.status === 'clarification_needed'
                      ? 'border-amber-300 bg-amber-50/80 dark:border-amber-900 dark:bg-amber-950/50'
                      : 'border-indigo-200 bg-white dark:border-slate-800 dark:bg-slate-900'
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="space-y-1.5 flex-1">
                      <div className="text-xs font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                        Question: “{report.question}”
                      </div>
                      <p className="text-base font-medium text-slate-900 dark:text-white leading-relaxed">
                        {report.direct_answer}
                      </p>
                    </div>
                    {report.status === 'success' && (
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          onClick={() => handleTogglePinReport(report)}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-medium transition ${
                            isReportPinned(report.question)
                              ? 'bg-indigo-600 text-white border-indigo-600 shadow'
                              : 'border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800'
                          }`}
                        >
                          <Pin className="w-3.5 h-3.5" />
                          <span>{isReportPinned(report.question) ? 'Pinned to Canvas' : 'Pin to Canvas'}</span>
                        </button>
                        <button
                          onClick={() => handleExportExecutiveDossier(report.question)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                        >
                          <FileText className="w-3.5 h-3.5" /> Executive Report
                        </button>
                        <button
                          onClick={handleSaveCurrentAnalysis}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                        >
                          <BookmarkPlus className="w-3.5 h-3.5" /> Save
                        </button>
                        <button
                          onClick={handleExportCsv}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                        >
                          <Download className="w-3.5 h-3.5" /> Export CSV
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Key Metric Cards */}
                  {report.key_metrics && report.key_metrics.length > 0 && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mt-4 pt-4 border-t border-slate-100 dark:border-slate-800">
                      {report.key_metrics.map((m, i) => (
                        <div
                          key={i}
                          className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700"
                        >
                          <div className="text-xs text-slate-500 dark:text-slate-400">{m.label}</div>
                          <div className="text-xl font-bold text-slate-900 dark:text-white mt-1">
                            {m.value}
                          </div>
                          {m.delta && (
                            <div className="text-[11px] text-indigo-600 dark:text-indigo-400 mt-0.5">
                              {m.delta}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Interactive Chart & Evidence-Based Insights */}
                {report.status === 'success' && (
                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <div className="lg:col-span-2">
                      {report.visualization && (
                        <ChartRenderer visualization={report.visualization} />
                      )}
                    </div>

                    <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm space-y-4">
                      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                        Evidence-Based Insights & Recommendations
                      </h3>
                      <div className="space-y-3">
                        {report.insights.map((ins, i) => (
                          <div
                            key={i}
                            className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700 text-xs space-y-1"
                          >
                            <div className="font-semibold text-slate-900 dark:text-white flex items-center justify-between">
                              <span>{ins.title}</span>
                              <span className="font-mono text-[11px] text-indigo-600 dark:text-indigo-400">
                                {ins.supporting_metric}
                              </span>
                            </div>
                            <p className="text-slate-600 dark:text-slate-300">{ins.description}</p>
                          </div>
                        ))}
                      </div>

                      {report.anomalies && report.anomalies.length > 0 && (
                        <div className="p-3 rounded-lg bg-amber-50 dark:bg-amber-950/50 border border-amber-200 dark:border-amber-900 text-xs space-y-1">
                          <div className="font-semibold text-amber-800 dark:text-amber-300">
                            Detected Anomalies
                          </div>
                          {report.anomalies.map((anom, idx) => (
                            <p key={idx} className="text-amber-700 dark:text-amber-300">
                              • {anom}
                            </p>
                          ))}
                        </div>
                      )}

                      {report.recommendations && report.recommendations.length > 0 && (
                        <div className="pt-2 border-t border-slate-100 dark:border-slate-800 text-xs space-y-1.5">
                          <div className="font-semibold text-slate-700 dark:text-slate-300">
                            Recommended Actions
                          </div>
                          {report.recommendations.map((rec, idx) => (
                            <p key={idx} className="text-slate-600 dark:text-slate-400">
                              → {rec}
                            </p>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* SQL Inspector */}
                <SqlInspector
                  sqlQuery={report.sql_query}
                  sqlExplanation={report.sql_explanation}
                  confidenceLevel={report.confidence_level}
                  dataLimitations={report.data_limitations}
                />

                {/* Searchable Result Table */}
                {report.execution && report.execution.rows.length > 0 && (
                  <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
                    <div className="px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-semibold">
                        Verified Query Result Table ({filteredRows.length} of{' '}
                        {report.execution.row_count} rows)
                      </span>
                      <input
                        type="text"
                        value={tableSearch}
                        onChange={(e) => setTableSearch(e.target.value)}
                        placeholder="Filter table rows..."
                        className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 text-xs"
                      />
                    </div>
                    <div className="overflow-x-auto max-h-80">
                      <table className="w-full text-left border-collapse text-xs">
                        <thead>
                          <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800">
                            {report.execution.columns.map((col) => (
                              <th key={col} className="py-2.5 px-4 font-semibold">
                                {col}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                          {filteredRows.slice(0, 100).map((row, rIdx) => (
                            <tr key={rIdx} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                              {report.execution!.columns.map((col) => (
                                <td key={col} className="py-2 px-4 font-mono">
                                  {String(row[col] ?? '')}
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
          </div>
        )}

        {/* TAB 2: EXECUTIVE DASHBOARD */}
        {activeTab === 'dashboard' && (
          <ExecutiveDashboard
            datasetId={selectedDatasetId}
            schema={schema}
            pinnedReports={pinnedReports}
            onUnpin={handleUnpinReport}
            onExportReport={handleExportExecutiveDossier}
            onAskQuestion={(q) => {
              setActiveTab('ask');
              handleAsk(q);
            }}
          />
        )}

        {/* TAB 3: DATA SOURCES & SCHEMA */}
        {activeTab === 'datasources' && (
          <DataQualityPanel schema={schema} onUploadFile={handleFileUpload} />
        )}

        {/* TAB 4: QUERY HISTORY */}
        {activeTab === 'history' && (
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700">
                  <th className="py-3 px-4">Timestamp</th>
                  <th className="py-3 px-4">Question</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Rows</th>
                  <th className="py-3 px-4">Duration</th>
                  <th className="py-3 px-4">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {historyList.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-10 px-4 text-center text-slate-500">
                      No queries executed in this session yet. Ask a question in the workspace to see the live audit trail.
                    </td>
                  </tr>
                ) : (
                  historyList.map((item) => (
                  <tr key={item.id}>
                    <td className="py-2.5 px-4 font-mono text-slate-500">{item.timestamp}</td>
                    <td className="py-2.5 px-4 font-medium">{item.question}</td>
                    <td className="py-2.5 px-4">
                      <span
                        className={`px-2 py-0.5 rounded text-[11px] font-medium ${
                          item.status === 'success'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-red-50 text-red-700'
                        }`}
                      >
                        {item.status}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 font-mono">{item.row_count}</td>
                    <td className="py-2.5 px-4 font-mono">{item.duration_ms} ms</td>
                    <td className="py-2.5 px-4">
                      <button
                        onClick={() => {
                          setActiveTab('ask');
                          handleAsk(item.question);
                        }}
                        className="text-indigo-600 hover:underline font-medium"
                      >
                        Re-run
                      </button>
                    </td>
                  </tr>
                ))
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* TAB 5: SAVED ANALYSES */}
        {activeTab === 'saved' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {savedList.length === 0 ? (
              <div className="p-8 rounded-xl border border-slate-200 dark:border-slate-800 text-center text-sm text-slate-500 col-span-2">
                No saved analyses yet. Click “Save” on any analytical result to bookmark it here.
              </div>
            ) : (
              savedList.map((item) => (
                <div
                  key={item.id}
                  className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold text-sm">{item.title}</h3>
                    <button
                      onClick={async () => {
                        await deleteSavedAnalysis(item.id);
                        setSavedList(await fetchSavedAnalyses());
                      }}
                      className="text-slate-400 hover:text-red-600"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300">{item.direct_answer}</p>
                  <pre className="p-2.5 rounded bg-slate-950 text-emerald-400 font-mono text-[11px] overflow-x-auto">
                    {item.sql_query}
                  </pre>
                  <div className="pt-1 flex justify-end">
                    <button
                      onClick={() => {
                        setActiveTab('ask');
                        handleAsk(item.question);
                      }}
                      className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                    >
                      Re-run in Workspace →
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* TAB 6: OBSERVABILITY & EVALUATION */}
        {activeTab === 'observability' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
              <div>
                <h3 className="text-base font-bold">Automated Ground-Truth Evaluation Suite</h3>
                <p className="text-xs text-slate-500">
                  Tests 8 representative NL2SQL, multi-table JOIN, correlation, and SQL injection
                  scenarios against verified ground-truth database results.
                </p>
              </div>
              <button
                onClick={handleRunEvaluation}
                disabled={runningEval}
                className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold inline-flex items-center gap-2"
              >
                <Play className="w-4 h-4" />
                <span>{runningEval ? 'Running Suite...' : 'Run Evaluation Benchmark'}</span>
              </button>
            </div>

            {observability?.observability && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                  <div className="text-xs text-slate-500">Total Requests</div>
                  <div className="text-xl font-bold mt-1">
                    {observability.observability.total_requests}
                  </div>
                </div>
                <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                  <div className="text-xs text-slate-500">Security Blocks Enforced</div>
                  <div className="text-xl font-bold text-red-600 mt-1">
                    {observability.observability.security_blocked_count}
                  </div>
                </div>
                <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                  <div className="text-xs text-slate-500">Avg SQL Execution</div>
                  <div className="text-xl font-bold mt-1">
                    {observability.observability.avg_sql_execution_ms} ms
                  </div>
                </div>
                <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                  <div className="text-xs text-slate-500">Cache Hits</div>
                  <div className="text-xl font-bold text-emerald-600 mt-1">
                    {observability.observability.cache_hits}
                  </div>
                </div>
              </div>
            )}

            {evalResult && (
              <div className="p-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-4">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/50">
                    <div className="text-xs text-emerald-700 dark:text-emerald-300">
                      SQL Execution Rate
                    </div>
                    <div className="text-lg font-bold text-emerald-800 dark:text-emerald-200">
                      {evalResult.metrics.sql_execution_success_rate_pct}%
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/50">
                    <div className="text-xs text-emerald-700 dark:text-emerald-300">
                      Result Correctness
                    </div>
                    <div className="text-lg font-bold text-emerald-800 dark:text-emerald-200">
                      {evalResult.metrics.result_correctness_rate_pct}%
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/50">
                    <div className="text-xs text-emerald-700 dark:text-emerald-300">
                      Schema Grounding
                    </div>
                    <div className="text-lg font-bold text-emerald-800 dark:text-emerald-200">
                      {evalResult.metrics.schema_grounding_accuracy_pct}%
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/50">
                    <div className="text-xs text-emerald-700 dark:text-emerald-300">
                      Security Guardrails
                    </div>
                    <div className="text-lg font-bold text-emerald-800 dark:text-emerald-200">
                      {evalResult.metrics.security_and_guardrail_pass_rate_pct}%
                    </div>
                  </div>
                </div>

                {Array.isArray(evalResult.results) && evalResult.results.length > 0 && (
                  <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="bg-slate-50 dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300">
                          <th className="py-2.5 px-3">Scenario ID</th>
                          <th className="py-2.5 px-3">Question</th>
                          <th className="py-2.5 px-3">Expected</th>
                          <th className="py-2.5 px-3">Actual</th>
                          <th className="py-2.5 px-3">Verdict</th>
                          <th className="py-2.5 px-3 text-right">Latency</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {evalResult.results.map((r: any, idx: number) => (
                          <tr key={r.id || idx} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                            <td className="py-2 px-3 font-mono text-slate-500">{r.id}</td>
                            <td className="py-2 px-3 font-medium text-slate-900 dark:text-slate-100">{r.question}</td>
                            <td className="py-2 px-3 font-mono">{r.expected_status}</td>
                            <td className="py-2 px-3 font-mono">{r.actual_status}</td>
                            <td className="py-2 px-3">
                              <span
                                className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                                  r.passed
                                    ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                                    : 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
                                }`}
                              >
                                {r.passed ? 'PASSED' : 'FAILED'}
                              </span>
                            </td>
                            <td className="py-2 px-3 text-right font-mono">{r.duration_ms ?? '-'} ms</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* TAB 7: SETTINGS */}
        {activeTab === 'settings' && (
          <div className="space-y-6">
            {/* Backend Connection Card */}
            <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-sm flex items-center gap-2">
                    <Server className="w-4 h-4 text-indigo-600" />
                    <span>FastAPI Backend & Serverless API Connection</span>
                  </h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Configure the API endpoint used by InsightFlow AI. By default, it targets the relative <code>/api</code> route on Vercel or your local FastAPI server.
                  </p>
                </div>
                <div className={`px-2.5 py-1 rounded-full text-xs font-semibold flex items-center gap-1.5 ${
                  isLiveConnected
                    ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300'
                }`}>
                  <span className={`w-2 h-2 rounded-full ${isLiveConnected ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'}`} />
                  <span>{isLiveConnected ? 'Live Connection Active' : 'Offline / Demo Mode'}</span>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 pt-2">
                <input
                  type="text"
                  value={customApiBase}
                  onChange={(e) => setCustomApiBaseState(e.target.value)}
                  placeholder="e.g. /api or http://localhost:8000/api"
                  className="flex-1 px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono"
                />
                <button
                  onClick={handleTestConnection}
                  disabled={testingConnection}
                  className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-sm transition disabled:opacity-60 flex items-center justify-center gap-1.5"
                >
                  <Wifi className="w-3.5 h-3.5" />
                  <span>{testingConnection ? 'Testing...' : 'Test & Connect'}</span>
                </button>
                <button
                  onClick={() => {
                    setCustomApiBaseState('/api');
                    setApiBase('/api');
                    handleTestConnection();
                  }}
                  className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 transition"
                >
                  Reset to Default
                </button>
                <button
                  onClick={handleToggleDemo}
                  className="px-3 py-2 rounded-lg border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 text-xs font-medium hover:bg-indigo-50 dark:hover:bg-indigo-950/50 transition"
                >
                  {demoActive ? 'Switch to Live Mode' : 'Force Demo Mode'}
                </button>
              </div>
            </div>

            <div className="p-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-5">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-sm">Strict Local-Only Privacy Mode</h3>
                  <p className="text-xs text-slate-500">
                    When enabled, all question understanding, Text-to-SQL compilation, and statistical
                    insights execute 100% locally without calling the external Gemini API.
                  </p>
                </div>
                <input
                  type="checkbox"
                  checked={localOnlyMode}
                  onChange={(e) => setLocalOnlyMode(e.target.checked)}
                  className="w-5 h-5 accent-indigo-600"
                />
              </div>

              <div className="pt-4 border-t border-slate-200 dark:border-slate-800 text-xs space-y-2">
                <div className="font-semibold">Database Security Policy (Active & Enforced)</div>
                <ul className="list-disc pl-5 space-y-1 text-slate-600 dark:text-slate-400">
                  <li>SQLite connections use strictly read-only URI mode (?mode=ro) and PRAGMA query_only=ON.</li>
                  <li>DDL/DML statements (INSERT, UPDATE, DELETE, DROP, ALTER, ATTACH, PRAGMA) are blocked.</li>
                  <li>Stacked SQL statements, block comments, and catalog extraction queries are rejected.</li>
                  <li>Instruction-level execution timeout and maximum row limits are enforced on every query.</li>
                </ul>
              </div>
            </div>
          </div>
        )}
      </main>

      <ForecastModal
        datasetId={selectedDatasetId}
        isOpen={isForecastOpen}
        onClose={() => setIsForecastOpen(false)}
        initialForecast={report?.forecast}
      />

      <SimulationModal
        datasetId={selectedDatasetId}
        isOpen={isSimulationOpen}
        onClose={() => setIsSimulationOpen(false)}
        initialSimulation={report?.simulation}
      />
    </div>
  );
}

export default App;
