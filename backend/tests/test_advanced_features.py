"""Automated test suite verifying predictive forecasting and what-if simulation features."""
import unittest
from fastapi.testclient import TestClient
from app.main import app


class TestAdvancedAnalytics(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_forecast_api_endpoint(self) -> None:
        """Verifies direct /api/analytics/forecast endpoint with confidence intervals."""
        res = self.client.post(
            "/api/analytics/forecast",
            json={"dataset_id": "kaggle_superstore", "metric": "sales", "time_dimension": "order_month", "periods_ahead": 6},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["metric_name"], "sales")
        self.assertEqual(data["periods_ahead"], 6)
        self.assertIn(data["trend_direction"], ("upward", "downward", "stable"))
        self.assertGreater(len(data["points"]), 20)
        # Check last point has confidence intervals
        last_pt = data["points"][-1]
        self.assertIsNotNone(last_pt["forecast"])
        self.assertIsNotNone(last_pt["lower_95"])
        self.assertIsNotNone(last_pt["upper_95"])
        self.assertGreaterEqual(last_pt["upper_95"], last_pt["forecast"])
        self.assertLessEqual(last_pt["lower_95"], last_pt["forecast"])

    def test_simulate_api_endpoint(self) -> None:
        """Verifies direct /api/analytics/simulate endpoint with microeconomic elasticity modeling."""
        res = self.client.post(
            "/api/analytics/simulate",
            json={"dataset_id": "kaggle_superstore", "price_change_pct": 5.0, "marketing_change_pct": 10.0, "discount_change_pct": -2.0},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["target_metric"], "Total Net Profit")
        self.assertGreater(len(data["factors"]), 0)
        self.assertIn(data["risk_level"], ("Low", "Moderate", "High"))
        self.assertIsNotNone(data["simulated_outcome"])
        self.assertIsNotNone(data["delta_value"])

    def test_ask_forecast_natural_language(self) -> None:
        """Verifies natural language question containing 'forecast' triggers predictive enrichment."""
        res = self.client.post(
            "/api/ask",
            json={"question": "Forecast monthly revenue for the next 6 months", "dataset_id": "kaggle_superstore"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertIsNotNone(data.get("forecast"))
        self.assertEqual(data["forecast"]["periods_ahead"], 6)
        self.assertGreater(len(data["forecast"]["points"]), 0)

    def test_ask_what_if_natural_language(self) -> None:
        """Verifies natural language question containing 'what if' triggers simulation enrichment."""
        res = self.client.post(
            "/api/ask",
            json={"question": "What if we increase price by 5% and marketing spend by 10%?", "dataset_id": "kaggle_superstore"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertIsNotNone(data.get("simulation"))
        self.assertIn("Microeconomic Elasticity Model", data["simulation"]["formula_explanation"])

