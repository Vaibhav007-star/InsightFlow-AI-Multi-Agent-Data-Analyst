"""FastAPI REST API routes for InsightFlow AI."""
import csv
import io
from typing import Any, Dict, Optional
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.agents.schema_discovery import schema_discovery_agent
from app.analytics.evaluator import run_evaluation_suite
from app.analytics.forecasting import forecasting_engine, simulation_engine
from app.analytics.overview import build_dataset_overview, get_dataset_preview
from app.core.config import settings
from app.core.gemini_client import gemini_client
from app.database.manager import DataIngestionError, db_manager
from app.models.schemas import (
    AnalyticalReportOutput,
    AskQuestionRequest,
    ForecastRequest,
    ForecastResult,
    SaveAnalysisRequest,
    SimulationRequest,
    WhatIfSimulationResult,
)
from app.orchestration.orchestrator import orchestrator

router = APIRouter()

SUGGESTED_QUESTIONS = [
    "What is our total revenue?",
    "Which regions generated the most revenue?",
    "Show monthly revenue for the previous 12 months.",
    "Which products have the highest profit margins?",
    "Which customer segments generate the most revenue?",
    "Show the relationship between advertising spend and revenue.",
    "Which regions are underperforming?",
    "Compare monthly sales for our top five regions.",
]


@router.get("/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "healthy",
        "app_name": settings.app_name,
        "version": settings.version,
        "ai_status": gemini_client.status_summary(),
        "datasets_count": len(db_manager.list_datasets()),
        "suggested_questions": SUGGESTED_QUESTIONS,
    }


@router.get("/datasets")
def list_datasets() -> Dict[str, Any]:
    return {"datasets": db_manager.list_datasets()}


@router.get("/datasets/{dataset_id}/schema")
def get_dataset_schema(dataset_id: str, refresh: bool = Query(False)) -> Any:
    try:
        return schema_discovery_agent.discover(dataset_id=dataset_id, force_refresh=refresh)
    except DataIngestionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/datasets/{dataset_id}/overview")
def get_dataset_overview(dataset_id: str) -> Dict[str, Any]:
    try:
        return build_dataset_overview(dataset_id=dataset_id)
    except DataIngestionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/datasets/{dataset_id}/preview")
def preview_dataset(dataset_id: str, limit: int = Query(12, ge=1, le=100)) -> Dict[str, Any]:
    try:
        return get_dataset_preview(dataset_id=dataset_id, limit=limit)
    except DataIngestionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/datasets/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    custom_dataset_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    try:
        content = await file.read()
        ds_info = db_manager.ingest_uploaded_file(
            filename=file.filename or "uploaded.csv",
            file_bytes=content,
            custom_dataset_id=custom_dataset_id,
        )
        orchestrator.invalidate_cache(ds_info["dataset_id"])
        schema = schema_discovery_agent.discover(ds_info["dataset_id"], force_refresh=True)
        return {"dataset": ds_info, "schema": schema}
    except DataIngestionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ask", response_model=AnalyticalReportOutput)
def ask_question(payload: AskQuestionRequest) -> AnalyticalReportOutput:
    try:
        return orchestrator.run_workflow(payload)
    except DataIngestionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/reset")
def reset_session_context(session_id: str) -> Dict[str, str]:
    orchestrator.reset_session(session_id)
    return {"status": "reset", "session_id": session_id}


@router.post("/analytics/forecast", response_model=ForecastResult)
def generate_forecast(payload: ForecastRequest) -> ForecastResult:
    try:
        return forecasting_engine.forecast_from_database(
            dataset_id=payload.dataset_id,
            metric=payload.metric,
            time_dim=payload.time_dimension,
            periods_ahead=payload.periods_ahead,
        )
    except DataIngestionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Forecasting error: {str(exc)}") from exc


@router.post("/analytics/simulate", response_model=WhatIfSimulationResult)
def simulate_scenario(payload: SimulationRequest) -> WhatIfSimulationResult:
    try:
        return simulation_engine.simulate(
            dataset_id=payload.dataset_id,
            price_change_pct=payload.price_change_pct,
            marketing_change_pct=payload.marketing_change_pct,
            discount_change_pct=payload.discount_change_pct,
        )
    except DataIngestionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Simulation error: {str(exc)}") from exc


@router.get("/history")
def get_query_history() -> Dict[str, Any]:
    return {"history": orchestrator.get_history()}


@router.get("/saved-analyses")
def list_saved_analyses() -> Dict[str, Any]:
    return {"saved_analyses": orchestrator.get_saved_analyses()}


@router.post("/saved-analyses")
def create_saved_analysis(payload: SaveAnalysisRequest) -> Dict[str, Any]:
    saved = orchestrator.save_analysis(payload.model_dump())
    return {"saved_analysis": saved}


@router.delete("/saved-analyses/{analysis_id}")
def delete_saved_analysis(analysis_id: str) -> Dict[str, Any]:
    deleted = orchestrator.delete_saved_analysis(analysis_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Saved analysis not found.")
    return {"status": "deleted", "id": analysis_id}


@router.post("/export/csv")
def export_query_csv(payload: AskQuestionRequest) -> StreamingResponse:
    report = orchestrator.run_workflow(payload)
    if report.status != "success" or not report.execution or not report.execution.rows:
        raise HTTPException(status_code=400, detail="No query result rows available to export.")

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=report.execution.columns)
    writer.writeheader()
    writer.writerows(report.execution.rows)
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{payload.dataset_id}_export.csv"'},
    )


@router.post("/export/report")
def export_executive_report(payload: AskQuestionRequest) -> StreamingResponse:
    report = orchestrator.run_workflow(payload)
    metrics_html = "".join(
        f'<div class="kpi"><span class="kpi-val">{m.value}</span><span class="kpi-lbl">{m.label}</span></div>'
        for m in report.key_metrics
    )
    insights_html = "".join(
        f'<li class="insight-item"><strong>{item.title}:</strong> {item.description} <em class="metric">({item.supporting_metric})</em></li>'
        for item in report.insights
    )
    rec_html = "".join(f"<li>{r}</li>" for r in report.recommendations)

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>InsightFlow AI — Executive Analytical Dossier</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #1e293b; line-height: 1.6; padding: 40px; max-width: 900px; margin: auto; }}
  .header {{ border-bottom: 2px solid #6366f1; padding-bottom: 16px; margin-bottom: 24px; }}
  .header h1 {{ margin: 0; font-size: 24px; color: #0f172a; }}
  .badge {{ background: #e0e7ff; color: #4338ca; padding: 4px 10px; border-radius: 9999px; font-size: 12px; font-weight: 600; display: inline-block; margin-top: 8px; }}
  .question-box {{ background: #f8fafc; border-left: 4px solid #6366f1; padding: 14px 18px; margin: 20px 0; font-size: 16px; font-weight: 500; }}
  .kpi-grid {{ display: flex; gap: 16px; margin: 24px 0; }}
  .kpi {{ flex: 1; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; text-align: center; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }}
  .kpi-val {{ font-size: 24px; font-weight: 700; color: #1e293b; display: block; }}
  .kpi-lbl {{ font-size: 12px; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }}
  .section {{ margin-top: 28px; }}
  .section h2 {{ font-size: 16px; color: #334155; text-transform: uppercase; letter-spacing: 0.5px; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; }}
  .sql-box {{ background: #0f172a; color: #38bdf8; padding: 12px; border-radius: 6px; font-family: monospace; font-size: 12px; overflow-x: auto; }}
  ul {{ padding-left: 20px; }}
  li {{ margin-bottom: 8px; }}
  @media print {{ body {{ padding: 0; }} }}
</style>
</head>
<body>
<div class="header">
  <h1>InsightFlow AI — Executive Analytics Briefing</h1>
  <div class="badge">Dataset: {payload.dataset_id} • Confidence: {report.confidence_level}</div>
</div>
<div class="question-box"><strong>Analytical Query:</strong> {report.question}</div>
<p><strong>Executive Answer:</strong> {report.direct_answer}</p>
<div class="kpi-grid">{metrics_html}</div>
<div class="section">
  <h2>Synthesized Key Insights</h2>
  <ul>{insights_html or "<li>Verified numerical insights computed.</li>"}</ul>
</div>
<div class="section">
  <h2>Strategic Business Recommendations</h2>
  <ul>{rec_html or "<li>Proceed with standard monitoring.</li>"}</ul>
</div>
<div class="section">
  <h2>Transparent Validated SQL Query</h2>
  <div class="sql-box">{report.sql_query}</div>
</div>
</body>
</html>"""

    return StreamingResponse(
        iter([html]),
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="Executive_Briefing_{payload.dataset_id}.html"'},
    )


@router.get("/observability")
def get_observability() -> Dict[str, Any]:
    return {
        "observability": orchestrator.get_observability_summary(),
        "ai_status": gemini_client.status_summary(),
    }


@router.post("/evaluate")
def run_evaluation(dataset_id: str = Query("kaggle_superstore")) -> Dict[str, Any]:
    try:
        return run_evaluation_suite(dataset_id=dataset_id)
    except DataIngestionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
