"""Application-level tests for the cover letter workspace."""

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
    "USER_HASH_SALT": "test-hash-salt-with-at-least-32-characters",
}


def create_cover_letter_app(settings=None):
    environment = {
        "ENABLE_PUBLIC_OPENAI_ANALYSIS": "false",
        "ENABLE_PUBLIC_RESUME_OPTIMIZATION": "false",
        "ENABLE_PUBLIC_COVER_LETTER_GENERATION": "false",
    }

    if settings:
        environment.update(settings)

    with patch.dict(os.environ, environment, clear=False):
        app = AppTest.from_file(PORTFOLIO_APP_PATH)

        app.secrets = {"test_isolation": True}

        app.run(timeout=30)

        app.radio(key="platform_navigation").set_value("Career Assistance").run(
            timeout=30
        )

        app.selectbox(key="career_tool_navigation").set_value(
            "Cover Letter Generator"
        ).run(timeout=30)

    return app


def test_cover_letter_workspace_renders():
    app = create_cover_letter_app()

    assert len(app.exception) == 0

    assert any(
        "Tell your professional story." in element.value for element in app.markdown
    )

    assert any(
        "Explore a fictional example" in element.label for element in app.expander
    )

    assert any(metric.label == "Offline quality checks passed" for metric in app.metric)


def test_cover_letter_disabled_by_default():
    app = create_cover_letter_app()

    assert len(app.exception) == 0
    assert len(app.text_area) == 0

    assert any(
        "Live cover letter generation is currently unavailable" in element.value
        for element in app.info
    )


def test_cover_letter_requires_authentication():
    settings = {
        **LIVE_SETTINGS,
        "ENABLE_PUBLIC_COVER_LETTER_GENERATION": "true",
    }

    app = create_cover_letter_app(settings)

    assert len(app.exception) == 0
    assert len(app.text_area) == 0

    assert any("safely disabled" in element.value for element in app.error)


def test_cover_letter_has_independent_feature_control():
    app = create_cover_letter_app(LIVE_SETTINGS)

    assert len(app.exception) == 0
    assert len(app.text_area) == 0

    assert any(
        "Live cover letter generation is currently unavailable" in element.value
        for element in app.info
    )
