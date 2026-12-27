"""Tests for the protected interview preparation interface."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from job_match_agent import interview_ui

from job_match_agent.interview_demo import (
    SAMPLE_RESUME,
    SAMPLE_JOB_DESCRIPTION,
    load_saved_interview_example,
)

from job_match_agent.public_analysis import (
    QuotaServiceError,
)

from job_match_agent.public_openai import (
    PublicInputRejectedError,
)


@pytest.fixture
def environment(monkeypatch):
    config = SimpleNamespace(
        enabled=True,
        is_ready=True,
        user_limit=3,
        user_hash_salt=("test-hash-salt-with-at-least-32-characters"),
        supabase_url="https://project.supabase.co",
        supabase_secret_key="test-secret",
        max_resume_characters=10000,
        max_job_characters=10000,
    )

    mock_st = MagicMock()

    mock_st.session_state = {}
    mock_st.secrets = {"auth": {}}

    mock_st.user = SimpleNamespace(
        is_logged_in=True,
        iss="https://accounts.google.com",
        sub="test-user",
        email_verified=True,
        name="Test User",
    )

    mock_st.columns.return_value = (
        MagicMock(),
        MagicMock(),
    )

    mock_st.checkbox.return_value = True
    mock_st.button.return_value = True

    quota = MagicMock()

    quota.read_quota.return_value = SimpleNamespace(
        allowed=True,
        user_remaining=3,
    )

    quota.reserve_attempt.return_value = SimpleNamespace(
        allowed=True,
        user_remaining=2,
    )

    quota_factory = MagicMock(return_value=quota)

    resume_input = SimpleNamespace(
        text=SAMPLE_RESUME,
        error=None,
    )

    job_input = SimpleNamespace(
        text=SAMPLE_JOB_DESCRIPTION,
        error=None,
    )

    document_input = MagicMock(side_effect=[resume_input, job_input])

    report = load_saved_interview_example()

    generate = AsyncMock(return_value=report)

    auth = MagicMock(return_value=True)

    demo = MagicMock()
    session_report = MagicMock()

    monkeypatch.setattr(
        interview_ui,
        "st",
        mock_st,
    )

    monkeypatch.setattr(
        interview_ui,
        "auth_is_configured",
        auth,
    )

    monkeypatch.setattr(
        interview_ui,
        "SupabaseQuotaClient",
        quota_factory,
    )

    monkeypatch.setattr(
        interview_ui,
        "render_document_input",
        document_input,
    )

    monkeypatch.setattr(
        interview_ui,
        "run_public_interview_preparation",
        generate,
    )

    monkeypatch.setattr(
        interview_ui,
        "render_hero",
        MagicMock(),
    )

    monkeypatch.setattr(
        interview_ui,
        "render_workflow_steps",
        MagicMock(),
    )

    monkeypatch.setattr(
        interview_ui,
        "render_demo",
        demo,
    )

    monkeypatch.setattr(
        interview_ui,
        "render_session_report",
        session_report,
    )

    return SimpleNamespace(
        config=config,
        st=mock_st,
        quota=quota,
        quota_factory=quota_factory,
        resume_input=resume_input,
        job_input=job_input,
        document_input=document_input,
        generate=generate,
        auth=auth,
        demo=demo,
        report=report,
        session_report=session_report,
    )


@pytest.mark.parametrize(
    "setting",
    [None, "enabled", "is_ready"],
)
def test_unavailable_configuration(environment, setting):
    config = environment.config

    if setting is None:
        config = None

    else:
        setattr(config, setting, False)

    interview_ui.render_interview_preparation(config)

    environment.demo.assert_called_once()

    environment.quota_factory.assert_not_called()

    environment.generate.assert_not_awaited()


def test_missing_authentication(environment):
    environment.auth.return_value = False

    interview_ui.render_interview_preparation(environment.config)

    environment.quota_factory.assert_not_called()

    environment.generate.assert_not_awaited()


def test_signed_out_user(environment):
    environment.st.user.is_logged_in = False

    environment.st.session_state[interview_ui.REPORT_KEY] = environment.report

    interview_ui.render_interview_preparation(environment.config)

    environment.quota_factory.assert_not_called()

    environment.generate.assert_not_awaited()

    assert interview_ui.REPORT_KEY not in environment.st.session_state


@pytest.mark.parametrize(
    "attribute,value",
    [
        ("sub", None),
        ("iss", " "),
        ("email_verified", False),
        ("email_verified", 1),
    ],
)
def test_invalid_identity(environment, attribute, value):
    setattr(
        environment.st.user,
        attribute,
        value,
    )

    interview_ui.render_interview_preparation(environment.config)

    environment.quota_factory.assert_not_called()

    environment.generate.assert_not_awaited()


def test_quota_service_unavailable(environment):
    environment.quota.read_quota.side_effect = QuotaServiceError("Quota unavailable")

    interview_ui.render_interview_preparation(environment.config)

    environment.quota.reserve_attempt.assert_not_called()

    environment.generate.assert_not_awaited()


def test_account_quota_denied(environment):
    environment.quota.read_quota.return_value.allowed = False

    interview_ui.render_interview_preparation(environment.config)

    environment.document_input.assert_not_called()

    environment.quota.reserve_attempt.assert_not_called()

    environment.generate.assert_not_awaited()


@pytest.mark.parametrize(
    "document,attribute,value",
    [
        ("resume_input", "text", ""),
        ("job_input", "text", ""),
        ("resume_input", "text", "x" * 10001),
        ("job_input", "text", "x" * 10001),
        ("resume_input", "error", "Invalid resume"),
        ("job_input", "error", "Invalid job description"),
    ],
)
def test_invalid_submission(
    environment,
    document,
    attribute,
    value,
):
    setattr(
        getattr(environment, document),
        attribute,
        value,
    )

    interview_ui.render_interview_preparation(environment.config)

    environment.quota.reserve_attempt.assert_not_called()

    environment.generate.assert_not_awaited()


def test_privacy_confirmation_required(environment):
    environment.st.checkbox.return_value = False

    interview_ui.render_interview_preparation(environment.config)

    environment.quota.reserve_attempt.assert_not_called()

    environment.generate.assert_not_awaited()


def test_no_generation_without_submission(environment):
    environment.st.button.return_value = False

    interview_ui.render_interview_preparation(environment.config)

    environment.quota.reserve_attempt.assert_not_called()

    environment.generate.assert_not_awaited()


def test_reservation_denied(environment):
    environment.quota.reserve_attempt.return_value.allowed = False

    interview_ui.render_interview_preparation(environment.config)

    environment.quota.reserve_attempt.assert_called_once()

    environment.generate.assert_not_awaited()


def test_reservation_failure(environment):
    environment.quota.reserve_attempt.side_effect = QuotaServiceError(
        "Reservation failed"
    )

    interview_ui.render_interview_preparation(environment.config)

    environment.generate.assert_not_awaited()


def test_successful_interview_preparation(environment):
    def generate_report(**kwargs):
        environment.quota.reserve_attempt.assert_called_once()

        return environment.report

    environment.generate.side_effect = generate_report

    interview_ui.render_interview_preparation(environment.config)

    environment.generate.assert_awaited_once()

    assert environment.st.session_state[interview_ui.REPORT_KEY] == environment.report

    arguments = environment.generate.call_args.kwargs

    assert arguments["resume"] == SAMPLE_RESUME.strip()

    assert arguments["job_description"] == SAMPLE_JOB_DESCRIPTION.strip()

    assert arguments["config"] is environment.config

    assert arguments["safety_identifier"]

    environment.st.empty.return_value.metric.assert_called_with(
        "Shared AI analyses remaining",
        "2/3",
    )


@pytest.mark.parametrize(
    "error",
    [
        PublicInputRejectedError("Rejected input"),
        RuntimeError("Generation failure"),
    ],
)
def test_generation_failure_is_not_retried(
    environment,
    error,
):
    environment.generate.side_effect = error

    interview_ui.render_interview_preparation(environment.config)

    environment.quota.reserve_attempt.assert_called_once()

    environment.generate.assert_awaited_once()

    assert interview_ui.REPORT_KEY not in environment.st.session_state


def test_previous_user_report_is_removed(environment):
    environment.st.session_state.update(
        {
            interview_ui.USER_KEY: "previous-user",
            interview_ui.REPORT_KEY: environment.report,
        }
    )

    environment.st.button.return_value = False

    interview_ui.render_interview_preparation(environment.config)

    assert interview_ui.REPORT_KEY not in environment.st.session_state

    assert environment.st.session_state[interview_ui.USER_KEY] != "previous-user"

    environment.generate.assert_not_awaited()


def test_clear_session_preserves_other_workspaces(environment):
    environment.st.session_state.update(
        {
            interview_ui.REPORT_KEY: environment.report,
            interview_ui.USER_KEY: "test-user",
            "public_resume_optimization_report": "resume-report",
            "public_cover_letter_report": "cover-letter",
            "platform_navigation": "Career Assistance",
        }
    )

    interview_ui.clear_session()

    assert interview_ui.REPORT_KEY not in environment.st.session_state

    assert interview_ui.USER_KEY not in environment.st.session_state

    assert (
        environment.st.session_state["public_resume_optimization_report"]
        == "resume-report"
    )

    assert environment.st.session_state["public_cover_letter_report"] == "cover-letter"

    assert environment.st.session_state["platform_navigation"] == "Career Assistance"


def test_pdf_failure_preserves_other_downloads(
    environment,
    monkeypatch,
):
    environment.st.columns.return_value = (
        MagicMock(),
        MagicMock(),
        MagicMock(),
    )

    pdf_exporter = MagicMock(side_effect=ValueError("Unsupported PDF characters"))

    word_exporter = MagicMock(return_value=b"test-word-document")

    markdown_exporter = MagicMock(return_value="Test Markdown report")

    monkeypatch.setattr(
        interview_ui,
        "create_interview_preparation_pdf",
        pdf_exporter,
    )

    monkeypatch.setattr(
        interview_ui,
        "create_interview_preparation_docx",
        word_exporter,
    )

    monkeypatch.setattr(
        interview_ui,
        "build_interview_report",
        markdown_exporter,
    )

    interview_ui.render_downloads(
        environment.report,
        is_demo=True,
    )

    assert environment.st.download_button.call_count == 2

    word_exporter.assert_called_once()

    markdown_exporter.assert_called_once()

    environment.generate.assert_not_awaited()

    environment.quota.reserve_attempt.assert_not_called()
