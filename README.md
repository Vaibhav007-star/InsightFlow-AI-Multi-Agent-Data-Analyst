# InsightFlow AI — Multi-Agent Data Analyst

[![Vercel Deployment](https://img.shields.io/badge/Vercel-Live%20Demo-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://insightflow-ai-beta-bice.vercel.app)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React_18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![Gemini 2.5](https://img.shields.io/badge/Gemini%202.5%20Flash-8E75C2?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)

> 🌐 **Live Web Application**: [https://insightflow-ai-beta-bice.vercel.app](https://insightflow-ai-beta-bice.vercel.app)

**InsightFlow AI** is a production-oriented, multi-agent Natural Language to SQL (NL2SQL), interactive visualization, and business intelligence platform. It enables users to ask analytical questions in plain English against relational databases, CSVs, and Excel workbooks, automatically converting questions into validated read-only SQL queries, executing them with strict security guardrails, computing statistical insights, and rendering interactive Recharts visualizations.

---

## 1. Multi-Agent Architecture (8 Specialized Agents)

All user requests flow through a central, typed orchestrator (`backend/app/orchestration/orchestrator.py`) coordinating eight specialized agents:

| Stage | Agent | Module | Core Responsibility |
| :--- | :--- | :--- | :--- |
| **1** | **Data Discovery & Schema Agent** | `backend/app/agents/schema_discovery.py` | Discovers tables, columns, primary/foreign keys, data types, semantic roles (`date`, `numerical`, `categorical`, `identifier`), missing values, and duplicate counts without full table scans. |
| **2** | **Query Understanding Agent** | `backend/app/agents/query_understanding.py` | Parses plain-English questions into metrics, dimensions, filters, date ranges, and analytical intents (`summary`, `trend`, `ranking`, `segmentation`, `comparison`, `correlation`, `anomaly`, `join_analysis`), resolves multi-turn conversation follow-ups, and flags ambiguous or unanswerable queries. |
| **3** | **Text-to-SQL Agent** | `backend/app/agents/text_to_sql.py` | Converts structured analytical intent and schema metadata into explicit SQL queries using the Google Gen AI SDK (`gemini-2.5-flash`) with a deterministic local NL2SQL compiler fallback. |
| **4** | **SQL Validation & Security Agent** | `backend/app/agents/sql_validation.py` | Parses and validates generated SQL against `sql_validator.py` and `EXPLAIN QUERY PLAN`. Blocks `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `ATTACH`, `PRAGMA`, stacked queries, SQL comments, tautologies (`OR 1=1`), and system catalog probing (`sqlite_master`). |
| **5** | **Query Execution Agent** | `backend/app/agents/query_execution.py` | Executes validated SQL over a read-only SQLite URI connection (`?mode=ro` + `PRAGMA query_only = ON`) with instruction-level timeout enforcement (`set_progress_handler`) and row limits. |
| **6** | **Data Analysis & Insights Agent** | `backend/app/agents/data_analysis.py` | Computes exact totals, means, period-over-period growth rates, share-of-total percentages, z-score anomaly detection, and Pearson correlations (`r`), ensuring 100% numerical agreement with query output. |
| **7** | **Visualization Agent** | `backend/app/agents/visualization.py` | Automatically selects the appropriate visual encoding (`line`, `bar`, `horizontal_bar`, `pie`, `scatter`, or `table`) and prepares Recharts series configurations from real query results. |
| **8** | **Response & Reporting Agent** | `backend/app/agents/reporting.py` | Synthesizes the direct executive answer, KPI cards, evidence-based recommendations, plain-English SQL explanation, and data limitations/confidence qualifications. |

---

## 2. Included Real-World Kaggle Dataset

The repository includes a pre-populated multi-table SQLite database (`sample_data/insightflow_superstore.db`), CSV exports, and a multi-sheet Excel workbook (`sample_data/kaggle_superstore_workbook.xlsx`) modeled on the [Kaggle Superstore Dataset](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final) and [Superstore Sales Dataset](https://www.kaggle.com/datasets/rohitsahoo/sales-forecasting):

- **`orders`** (`1,200` rows): Order transactions across `2024-01-01` to `2025-12-31` (`order_id`, `order_date`, `order_month`, `order_quarter`, `order_year`, `ship_mode`, `customer_id`, `product_id`, `region`, `state`, `city`, `sales`, `quantity`, `discount`, `profit`, `profit_margin_pct`).
- **`customers`** (`80` rows): Customer profiles (`customer_id`, `customer_name`, `segment`, `country`, `region`, `state`, `city`, `postal_code`, `signup_date`).
- **`products`** (`18` rows): Product catalog (`product_id`, `category`, `sub_category`, `product_name`, `unit_cost`, `list_price`).
- **`regional_marketing`** (`96` rows): Monthly regional advertising spend and campaign metrics (`campaign_id`, `month`, `region`, `ad_spend`, `campaigns_count`, `impressions`, `attributed_revenue`).
- **`superstore_sales`** (`1,200` rows): Denormalized analytical table for fast single-table slicing alongside multi-table `JOIN` queries.

### Verified Dataset Baseline Figures
- **Total Revenue (`sales`)**: `$2,671,179.60`
- **Total Profit (`profit`)**: `$799,008.10`
- **Revenue by Region**:
  - **West**: `$878,807.79` (`$268,141.79` profit)
  - **East**: `$731,303.25` (`$214,611.75` profit)
  - **Central**: `$581,790.04` (`$171,887.54` profit)
  - **South**: `$479,278.52` (`$144,367.02` profit)

---

## 3. Setup and Running Instructions

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** (for the React + Vite frontend)

### Step 1: Configure Environment Variables (Optional Gemini API Key)
```bash
cp .env.example .env
```
- **With a Gemini API Key**: Set `GEMINI_API_KEY=your_key_here` in `.env` to enable cloud LLM structured generation via the Google Gen AI SDK (`google-genai`).
- **Without a Gemini API Key / Local-Only Mode**: Leave `GEMINI_API_KEY` blank or set `LOCAL_ONLY_MODE=true`. All 8 agents, NL2SQL compilation, multi-table joins, statistical insights, and visualizations work 100% locally without external API calls.

### Step 2: Start the FastAPI Backend
```bash
cd backend
pip install -r requirements.txt
PYTHONPATH=. uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
The API and interactive OpenAPI documentation will be available at `http://localhost:8000/docs`.

### Step 3: Start the React + TypeScript Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 4. Running the Automated Test Suite (20 Tests / 18 Required Scenarios)

Run the test suite using either `unittest` or `pytest`:

```bash
cd backend
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
Or with `pytest`:
```bash
cd backend
PYTHONPATH=. pytest tests/ -v
```

### Tested Scenarios (`backend/tests/test_insightflow.py`)
1. Simple aggregate query (`What is our total revenue?` → verified `$2,671,179.60`)
2. Explicit date range filtering (`2025-01-01` to `2025-06-30`)
3. Grouping and descending sort order by region
4. Multi-table `INNER JOIN` across `orders` and `customers`
5. Top-N product ranking (`LIMIT 5`)
6. Missing or invalid column detection and rejection
7. Out-of-domain / unanswerable question detection
8. Zero-row query result handling (`status="empty"`)
9. Invalid SQL syntax rejection via `EXPLAIN QUERY PLAN`
10. Destructive SQL blocking (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `ATTACH`)
11. SQL injection defense (stacked statements, `OR 1=1`, `UNION ALL SELECT ... sqlite_master`, block comments)
12. Malformed, empty, and oversized file upload rejection
13. Missing Gemini API credentials fallback verification
14. Simulated Gemini API failure resilience and bounded retry
15. Chart population verification against actual SQL rows
16. Multi-turn conversational follow-up context resolution
17. Empty (0-row) dataset handling
18. Row limit truncation (`max_rows_override`) and instruction-level query execution timeout (`timeout_override`)
19. Numerical agreement between KPI cards/insights and SQL output
20. End-to-end 8-case ground-truth Evaluation Benchmark Suite (`100.0%` pass rate)
