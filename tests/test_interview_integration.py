"""Application-level tests for the interview preparation workspace."""

import os
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PORTFOLIO_APP_PATH = PROJECT_ROOT / "portfolio_app.py"


LIVE_SETTINGS = {
    "ENABLE_PUBLIC_OPENAI_ANALYSIS": "true",
    "OPENAI_API_KEY": "test-key",
    "SUPABASE_URL": "https://project.supabase.co",
    "SUPABASE_SECRET_KEY": "test-secret-key",
    "USER_HASH_SALT": ("test-hash-salt-with-at-least-32-characters"),
}


def create_interview_app(settings=None):
    """Open the interview workspace with isolated configuration."""

    environment = {
        "ENABLE_PUBLIC_OPENAI_ANALYSIS": "false",
        "ENABLE_PUBLIC_RESUME_OPTIMIZATION": "false",
        "ENABLE_PUBLIC_COVER_LETTER_GENERATION": "false",
        "ENABLE_PUBLIC_INTERVIEW_PREPARATION": "false",
    }

    if settings:
        environment.update(settings)

    with (
        patch.dict(os.environ, environment, clear=False),
        patch("job_match_agent.interview_ui.SupabaseQuotaClient") as quota_factory,
        patch(
            "job_match_agent.interview_ui." "run_public_interview_preparation"
        ) as generate,
    ):
        app = AppTest.from_file(PORTFOLIO_APP_PATH)

        app.secrets = {"test_isolation": True}

        app.run(timeout=30)

        app.radio(key="platform_navigation").set_value("Career Assistance").run(
            timeout=30
        )

        app.selectbox(key="career_tool_navigation").set_value(
            "Interview Preparation"
        ).run(timeout=30)

        quota_factory.assert_not_called()

        generate.assert_not_called()

    return app


def test_interview_workspace_renders():
    app = create_interview_app()

    assert len(app.exception) == 0

    assert any("Prepare with confidence." in element.value for element in app.markdown)

    assert any(
        "Explore a fictional example" in element.label for element in app.expander
    )

    assert any(
        metric.label == "Offline quality checks passed" and metric.value == "7/7"
        for metric in app.metric
    )


def test_interview_disabled_by_default():
    app = create_interview_app()

    assert len(app.exception) == 0

    assert len(app.text_area) == 0

    assert any(
        "Live interview preparation is currently unavailable" in element.value
        for element in app.info
    )


def test_interview_requires_authentication():
    settings = {
        **LIVE_SETTINGS,
        "ENABLE_PUBLIC_INTERVIEW_PREPARATION": "true",
    }

    app = create_interview_app(settings)

    assert len(app.exception) == 0

    assert len(app.text_area) == 0

    assert any("safely disabled" in element.value for element in app.error)


def test_interview_has_independent_feature_control():
    app = create_interview_app(LIVE_SETTINGS)

    assert len(app.exception) == 0

    assert len(app.text_area) == 0

    assert any(
        "Live interview preparation is currently unavailable" in element.value
        for element in app.info
    )


def test_master_feature_control_cannot_be_bypassed():
    settings = {
        **LIVE_SETTINGS,
        "ENABLE_PUBLIC_OPENAI_ANALYSIS": "false",
        "ENABLE_PUBLIC_INTERVIEW_PREPARATION": "true",
    }

    app = create_interview_app(settings)

    assert len(app.exception) == 0

    assert len(app.text_area) == 0

    assert any(
        "Live interview preparation is currently unavailable" in element.value
        for element in app.info
    )
