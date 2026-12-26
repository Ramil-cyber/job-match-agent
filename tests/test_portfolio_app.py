import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PORTFOLIO_APP_PATH = PROJECT_ROOT / "portfolio_app.py"


class PortfolioAppTests(unittest.TestCase):

    def create_app(self, workspace="Home", settings=None):
        environment = {"ENABLE_PUBLIC_OPENAI_ANALYSIS": "false"}

        if settings:
            environment.update(settings)

        with patch.dict(os.environ, environment, clear=False):
            app = AppTest.from_file(PORTFOLIO_APP_PATH)
            app.secrets = {"test_isolation": True}
            app.run(timeout=30)

            if workspace != "Home":
                app.radio(key="platform_navigation").set_value(workspace).run(
                    timeout=30
                )

        return app

    def test_platform_homepage(self):
        app = self.create_app()

        self.assertEqual(len(app.exception), 0)

        self.assertEqual(
            app.radio(key="platform_navigation").options,
            [
                "Home",
                "Career Assistance",
                "Data Science Assistance",
                "Research Assistance",
            ],
        )

        self.assertTrue(
            any("Advance your career." in element.value for element in app.markdown)
        )

    def test_data_science_workspace(self):
        app = self.create_app("Data Science Assistance")

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.tabs), 0)

        self.assertTrue(
            any(
                "Python and R Coding Assistant" in element.value
                for element in app.subheader
            )
        )

    def test_research_workspace(self):
        app = self.create_app("Research Assistance")

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.tabs), 0)

        self.assertTrue(
            any(
                "Research Literature Assistant" in element.value
                for element in app.subheader
            )
        )

    def test_public_portfolio_renders_without_exceptions(self):
        app = self.create_app("Career Assistance")

        self.assertEqual(len(app.exception), 0)

        self.assertTrue(
            any("Match your experience." in element.value for element in app.markdown)
        )

    def test_public_portfolio_has_openai_only_tabs(self):
        app = self.create_app("Career Assistance")

        self.assertEqual(
            [tab.label for tab in app.tabs],
            [
                "View OpenAI Example",
                "Quality Evaluation",
                "How It Works",
            ],
        )

    def test_disabled_public_analysis_has_no_input_fields(self):
        app = self.create_app("Career Assistance")

        self.assertEqual(len(app.text_area), 0)

    def test_enabled_feature_without_auth_fails_closed(self):
        settings = {
            "ENABLE_PUBLIC_OPENAI_ANALYSIS": "true",
            "OPENAI_API_KEY": "test-key",
            "SUPABASE_URL": "https://project.supabase.co",
            "SUPABASE_SECRET_KEY": "test-secret-key",
            "USER_HASH_SALT": "test-hash-salt-with-at-least-32-characters",
        }

        app = self.create_app(
            "Career Assistance",
            settings=settings,
        )

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.text_area), 0)

        self.assertEqual(
            [tab.label for tab in app.tabs],
            [
                "Live OpenAI Analysis",
                "View OpenAI Example",
                "Quality Evaluation",
                "How It Works",
            ],
        )

        self.assertTrue(any("safely disabled" in error.value for error in app.error))


if __name__ == "__main__":
    unittest.main()
