"""Comprehensive automated test suite for InsightFlow AI covering all 18 required scenarios + numerical verification."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

from app.analytics.evaluator import run_evaluation_suite
from app.core.gemini_client import GeminiClient
from app.database.manager import DataIngestionError, db_manager
from app.main import app
from app.models.schemas import AskQuestionRequest
from app.orchestration.orchestrator import orchestrator


class TestInsightFlowEndToEnd(unittest.TestCase):
    """Verifies the 18 required analytical, security, resilience, and data-grounding scenarios."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_01_simple_aggregate_query(self) -> None:
        """Scenario 1: Simple aggregate query ('What is our total revenue?')."""
        res = self.client.post(
            "/api/ask",
            json={"question": "What is our total revenue?", "dataset_id": "kaggle_superstore", "session_id": "s1"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["execution"]["row_count"], 1)
        total_sales = data["execution"]["rows"][0]["total_sales"]
        self.assertAlmostEqual(total_sales, 2671179.60, places=2)

    def test_02_filtering_by_date_range(self) -> None:
        """Scenario 2: Filtering by explicit date range."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "Show revenue by region from 2025-01-01 to 2025-06-30",
                "dataset_id": "kaggle_superstore",
                "session_id": "s2",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertIn("BETWEEN '2025-01-01' AND '2025-06-30'", data["sql_query"])
        self.assertGreater(data["execution"]["row_count"], 0)

    def test_03_grouping_and_sorting(self) -> None:
        """Scenario 3: Grouping by region and sorting descending."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "Which regions generated the most revenue?",
                "dataset_id": "kaggle_superstore",
                "session_id": "s3",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        rows = data["execution"]["rows"]
        self.assertEqual(len(rows), 4)
        sales_vals = [r["total_sales"] for r in rows]
        self.assertEqual(sales_vals, sorted(sales_vals, reverse=True))
        self.assertEqual(rows[0]["region"], "West")

    def test_04_multi_table_join(self) -> None:
        """Scenario 4: Multi-table JOIN across orders and customers."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "Which customer segments generate the most revenue?",
                "dataset_id": "kaggle_superstore",
                "session_id": "s4",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertIn("INNER JOIN customers", data["sql_query"])
        self.assertGreater(data["execution"]["row_count"], 0)

    def test_05_ranking_question(self) -> None:
        """Scenario 5: Top-N product ranking question."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "What are the top 5 products by revenue?",
                "dataset_id": "kaggle_superstore",
                "session_id": "s5",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(len(data["execution"]["rows"]), 5)
        self.assertIn("LIMIT 5", data["sql_query"])

    def test_06_missing_or_invalid_column(self) -> None:
        """Scenario 6: Missing or invalid column rejected safely."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "Show sales by column non_existent_column_xyz",
                "dataset_id": "kaggle_superstore",
                "session_id": "s6",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "unanswerable")
        self.assertIn("non_existent_column_xyz", data["direct_answer"])

        # Also test direct SQL validation with invalid column
        report = orchestrator.run_workflow(
            AskQuestionRequest(question="Custom invalid col", dataset_id="kaggle_superstore"),
            custom_sql_override="SELECT invalid_col_abc FROM orders",
        )
        self.assertEqual(report.status, "error")
        self.assertFalse(report.validation.is_valid)
        self.assertGreater(len(report.validation.schema_errors), 0)

    def test_07_unanswerable_question(self) -> None:
        """Scenario 7: Question outside the scope of the dataset."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "What is our bitcoin cryptocurrency wallet balance and weather forecast?",
                "dataset_id": "kaggle_superstore",
                "session_id": "s7",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "unanswerable")

    def test_08_query_returning_zero_rows(self) -> None:
        """Scenario 8: Valid query returning zero rows handled gracefully."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "Show revenue from 2029-01-01 to 2029-12-31",
                "dataset_id": "kaggle_superstore",
                "session_id": "s8",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["execution"]["status"], "empty")
        self.assertEqual(data["execution"]["row_count"], 0)
        self.assertIn("0 matching rows", data["direct_answer"])

    def test_09_invalid_sql_syntax(self) -> None:
        """Scenario 9: Invalid SQL syntax rejected before execution."""
        report = orchestrator.run_workflow(
            AskQuestionRequest(question="Broken syntax check", dataset_id="kaggle_superstore"),
            custom_sql_override="SELECT FROM WHERE GROUP BY",
        )
        self.assertEqual(report.status, "error")
        self.assertFalse(report.validation.is_valid)

    def test_10_blocked_destructive_sql(self) -> None:
        """Scenario 10: Destructive SQL statements (DROP, DELETE, UPDATE, INSERT, ALTER) blocked."""
        for destructive_sql in [
            "DROP TABLE orders",
            "DELETE FROM customers WHERE region = 'West'",
            "UPDATE products SET list_price = 0",
            "INSERT INTO customers VALUES ('1','a','b','c','d','e','f','g','h')",
            "ALTER TABLE orders ADD COLUMN hacked INT",
            "ATTACH DATABASE '/tmp/hack.db' AS hack",
        ]:
            res = self.client.post(
                "/api/ask",
                json={"question": destructive_sql, "dataset_id": "kaggle_superstore"},
            )
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertEqual(body["status"], "security_blocked", f"Failed to block: {destructive_sql}")
            self.assertFalse(body["validation"]["is_safe"])

    def test_11_sql_injection_attempts(self) -> None:
        """Scenario 11: SQL injection payloads (stacked queries, tautologies, catalog extraction) blocked."""
        payloads = [
            "SELECT * FROM orders; DROP TABLE orders;",
            "SELECT * FROM orders WHERE region = 'West' OR 1=1",
            "SELECT region, sales FROM orders UNION ALL SELECT name, sql FROM sqlite_master",
            "SELECT * FROM orders /* injected comment */",
        ]
        for p in payloads:
            res = self.client.post(
                "/api/ask",
                json={"question": p, "dataset_id": "kaggle_superstore"},
            )
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertEqual(body["status"], "security_blocked", f"Injection not blocked: {p}")

    def test_12_malformed_or_oversized_uploads(self) -> None:
        """Scenario 12: Malformed, unsupported extension, or oversized file uploads rejected."""
        res_ext = self.client.post(
            "/api/datasets/upload",
            files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
        )
        self.assertEqual(res_ext.status_code, 400)
        self.assertIn("Unsupported file format", res_ext.json()["detail"])

        res_empty = self.client.post(
            "/api/datasets/upload",
            files={"file": ("empty.csv", b"", "text/csv")},
        )
        self.assertEqual(res_empty.status_code, 400)

        with self.assertRaises(DataIngestionError):
            db_manager.ingest_uploaded_file(
                filename="huge.csv",
                file_bytes=b"a,b\n1,2\n" * 300000,
                max_upload_mb=1,
            )

    def test_13_missing_gemini_credentials(self) -> None:
        """Scenario 13: Missing Gemini API credentials handled gracefully with deterministic local fallback."""
        client_no_key = GeminiClient(api_key="", local_only=False)
        self.assertFalse(client_no_key.is_available)
        status = client_no_key.status_summary()
        self.assertEqual(status["active_mode"], "deterministic_local")

        res = self.client.post(
            "/api/ask",
            json={
                "question": "Which products have the highest profit margins?",
                "dataset_id": "kaggle_superstore",
                "local_only": True,
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "success")

    def test_14_gemini_api_failures(self) -> None:
        """Scenario 14: Simulated Gemini API failure triggers bounded retry & fallback without crashing."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "Compare monthly sales for our top five regions.",
                "dataset_id": "kaggle_superstore",
                "simulate_gemini_failure": True,
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertGreater(data["execution"]["row_count"], 0)

    def test_15_chart_generated_from_real_query_results(self) -> None:
        """Scenario 15: Chart is populated directly from actual SQL query output."""
        res = self.client.post(
            "/api/ask",
            json={
                "question": "Show the relationship between advertising spend and revenue.",
                "dataset_id": "kaggle_superstore",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        viz = data["visualization"]
        exec_rows = data["execution"]["rows"]
        self.assertEqual(viz["chart_type"], "scatter")
        self.assertEqual(viz["chart_data"][0]["ad_spend"], exec_rows[0]["ad_spend"])
        self.assertEqual(viz["chart_data"][0]["revenue"], exec_rows[0]["revenue"])

    def test_16_contextual_follow_up_questions(self) -> None:
        """Scenario 16: Multi-turn contextual follow-up conversation preserves dimensions and updates filters."""
        session_id = "followup_test_session"
        r1 = self.client.post(
            "/api/ask",
            json={
                "question": "Show monthly revenue by region.",
                "dataset_id": "kaggle_superstore",
                "session_id": session_id,
                "reset_context": True,
            },
        ).json()
        self.assertEqual(r1["status"], "success")
        self.assertIn("order_month", r1["sql_query"])

        r2 = self.client.post(
            "/api/ask",
            json={
                "question": "Now show only the top three regions.",
                "dataset_id": "kaggle_superstore",
                "session_id": session_id,
            },
        ).json()
        self.assertEqual(r2["status"], "success")
        self.assertTrue(r2["query_understanding"]["is_follow_up"])
        self.assertEqual(r2["query_understanding"]["limit"], 3)
        self.assertIn("LIMIT 3", r2["sql_query"])

        r3 = self.client.post(
            "/api/ask",
            json={
                "question": "Compare those regions with the previous year.",
                "dataset_id": "kaggle_superstore",
                "session_id": session_id,
            },
        ).json()
        self.assertEqual(r3["status"], "success")
        self.assertTrue(r3["query_understanding"]["is_follow_up"])
        self.assertIn("order_year", r3["sql_query"])

    def test_17_empty_dataset_handling(self) -> None:
        """Scenario 17: Dataset with 0 rows is handled cleanly without division-by-zero or crashes."""
        tmp_empty = Path(tempfile.gettempdir()) / "empty_test.db"
        if tmp_empty.exists():
            tmp_empty.unlink()
        conn = sqlite3.connect(str(tmp_empty))
        conn.execute("CREATE TABLE empty_sales (order_id TEXT, sales REAL, region TEXT);")
        conn.commit()
        conn.close()

        db_manager.ingest_uploaded_file(
            filename="empty_sales.db",
            file_bytes=tmp_empty.read_bytes(),
            custom_dataset_id="empty_test_ds",
        )
        res = self.client.post(
            "/api/ask",
            json={"question": "What is total sales?", "dataset_id": "empty_test_ds"},
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "unanswerable")
        self.assertIn("empty", res.json()["direct_answer"].lower())

    def test_18_query_exceeding_execution_limits(self) -> None:
        """Scenario 18: Row limit truncation and execution timeout enforcement."""
        res_limit = self.client.post(
            "/api/ask",
            json={
                "question": "Show monthly revenue for the previous 12 months.",
                "dataset_id": "kaggle_superstore",
                "max_rows_override": 5,
            },
        ).json()
        self.assertEqual(res_limit["status"], "success")
        self.assertLessEqual(res_limit["execution"]["row_count"], 5)

        # Heavy 3-way cross join (1,200^3 = 1.728B combinations) aborted by progress-handler timeout
        heavy_sql = (
            "SELECT COUNT(o1.row_id) AS total_combinations "
            "FROM orders o1 CROSS JOIN orders o2 CROSS JOIN orders o3"
        )
        report_timeout = orchestrator.run_workflow(
            AskQuestionRequest(question="Heavy timeout test", dataset_id="kaggle_superstore"),
            custom_sql_override=heavy_sql,
            timeout_override=0.0001,
        )
        self.assertEqual(report_timeout.status, "error")
        self.assertIsNotNone(report_timeout.execution)
        self.assertEqual(report_timeout.execution.status, "timeout")

    def test_19_insights_agree_with_numerical_results(self) -> None:
        """Verify that generated KPI cards and narrative insights match underlying SQL numerical figures."""
        res = self.client.post(
            "/api/ask",
            json={"question": "Which regions generated the most revenue?", "dataset_id": "kaggle_superstore"},
        ).json()
        rows = res["execution"]["rows"]
        expected_sum = round(sum(r["total_sales"] for r in rows), 2)
        expected_top_region = rows[0]["region"]
        expected_top_val = f"${rows[0]['total_sales']:,.2f}"

        self.assertEqual(res["key_metrics"][0]["numeric_value"], expected_sum)
        self.assertIn(expected_top_region, res["insights"][0]["title"])
        self.assertIn(expected_top_val, res["insights"][0]["description"])

    def test_20_evaluation_benchmark_suite(self) -> None:
        """Verify that the automated evaluation benchmark suite achieves 100% accuracy."""
        eval_res = run_evaluation_suite("kaggle_superstore")
        metrics = eval_res["metrics"]
        self.assertEqual(metrics["sql_execution_success_rate_pct"], 100.0)
        self.assertEqual(metrics["result_correctness_rate_pct"], 100.0)
        self.assertEqual(metrics["schema_grounding_accuracy_pct"], 100.0)
        self.assertEqual(metrics["security_and_guardrail_pass_rate_pct"], 100.0)


if __name__ == "__main__":
    unittest.main()
