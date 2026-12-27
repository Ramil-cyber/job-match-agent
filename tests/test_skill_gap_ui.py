"""Tests for the protected skill gap analysis interface."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from job_match_agent import skill_gap_ui
from job_match_agent.public_analysis import (
    PublicAnalysisConfigurationError,
    QuotaServiceError,
)
from job_match_agent.public_openai import PublicInputRejectedError
from job_match_agent.skill_gap_demo import (
    SAMPLE_JOB_DESCRIPTION,
    SAMPLE_RESUME,
    load_saved_skill_gap_example,
)


@pytest.fixture
def environment(monkeypatch):
    """Provide an isolated, completely offline UI environment."""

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

    document_input = MagicMock(
        side_effect=[
            resume_input,
            job_input,
        ]
    )

    report = load_saved_skill_gap_example()

    analyze = AsyncMock(
        return_value=report,
    )

    auth = MagicMock(
        return_value=True,
    )

    demo = MagicMock()

    session_report = MagicMock()

    user_key = MagicMock(
        return_value="test-private-user-key",
    )

    safety_identifier = MagicMock(
        return_value="test-safety-identifier",
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "st",
        mock_st,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "auth_is_configured",
        auth,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "SupabaseQuotaClient",
        quota_factory,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "render_document_input",
        document_input,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "run_public_skill_gap_analysis",
        analyze,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "build_private_user_key",
        user_key,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "build_safety_identifier",
        safety_identifier,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "render_hero",
        MagicMock(),
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "render_section_header",
        MagicMock(),
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "render_workflow_steps",
        MagicMock(),
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "render_demo",
        demo,
    )

    monkeypatch.setattr(
        skill_gap_ui,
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
        report=report,
        analyze=analyze,
        auth=auth,
        demo=demo,
        session_report=session_report,
        user_key=user_key,
        safety_identifier=safety_identifier,
    )


def render(environment):
    """Render the workspace using the test configuration."""

    skill_gap_ui.render_skill_gap_analysis(environment.config)


def assert_no_analysis(environment):
    """Verify that no attempt or AI request occurred."""

    environment.quota.reserve_attempt.assert_not_called()

    environment.analyze.assert_not_called()


@pytest.mark.parametrize(
    "setting",
    [None, "enabled", "is_ready"],
)
def test_unavailable_configuration(
    environment,
    setting,
):
    if setting is None:
        environment.config = None

    else:
        setattr(
            environment.config,
            setting,
            False,
        )

    render(environment)

    environment.demo.assert_called_once()

    environment.quota_factory.assert_not_called()

    environment.document_input.assert_not_called()

    assert_no_analysis(environment)


def test_missing_authentication(environment):
    environment.auth.return_value = False

    render(environment)

    environment.st.error.assert_called_once()

    environment.quota_factory.assert_not_called()

    assert_no_analysis(environment)


def test_signed_out_user(environment):
    environment.st.user.is_logged_in = False

    render(environment)

    environment.st.button.assert_called_once()

    environment.quota_factory.assert_not_called()

    environment.document_input.assert_not_called()

    assert_no_analysis(environment)


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("iss", ""),
        ("sub", ""),
        ("iss", None),
        ("email_verified", False),
        ("email_verified", 1),
    ],
)
def test_invalid_account_identity(
    environment,
    attribute,
    value,
):
    setattr(
        environment.st.user,
        attribute,
        value,
    )

    render(environment)

    environment.st.error.assert_called_once()

    environment.quota_factory.assert_not_called()

    environment.document_input.assert_not_called()

    assert_no_analysis(environment)


@pytest.mark.parametrize(
    "error_type",
    [
        QuotaServiceError,
        PublicAnalysisConfigurationError,
    ],
)
def test_quota_service_unavailable(
    environment,
    error_type,
):
    environment.quota.read_quota.side_effect = error_type("Quota unavailable")

    render(environment)

    environment.st.error.assert_called_once()

    environment.document_input.assert_not_called()

    assert_no_analysis(environment)


def test_account_quota_denied(environment):
    environment.quota.read_quota.return_value.allowed = False

    render(environment)

    environment.st.warning.assert_called_once()

    environment.document_input.assert_not_called()

    assert_no_analysis(environment)


@pytest.mark.parametrize(
    ("document", "attribute", "value"),
    [
        ("resume_input", "error", "Invalid file"),
        ("job_input", "error", "Invalid file"),
        ("resume_input", "text", ""),
        ("job_input", "text", ""),
        ("resume_input", "text", "x" * 10001),
        ("job_input", "text", "x" * 10001),
    ],
)
def test_invalid_documents_do_not_reserve_quota(
    environment,
    document,
    attribute,
    value,
):
    input_object = getattr(
        environment,
        document,
    )

    setattr(
        input_object,
        attribute,
        value,
    )

    render(environment)

    environment.st.error.assert_called_once()

    assert_no_analysis(environment)


def test_privacy_confirmation_required(environment):
    environment.st.checkbox.return_value = False

    render(environment)

    environment.st.error.assert_called_once()

    assert_no_analysis(environment)


def test_unsubmitted_form_does_not_call_openai(
    environment,
):
    environment.st.button.return_value = False

    render(environment)

    assert environment.document_input.call_count == 2

    assert_no_analysis(environment)


def test_reservation_denied(environment):
    environment.quota.reserve_attempt.return_value.allowed = False

    render(environment)

    environment.quota.reserve_attempt.assert_called_once()

    environment.st.warning.assert_called_once()

    environment.analyze.assert_not_called()


def test_reservation_failure(environment):
    environment.quota.reserve_attempt.side_effect = QuotaServiceError(
        "Reservation unavailable"
    )

    render(environment)

    environment.quota.reserve_attempt.assert_called_once()

    environment.st.error.assert_called_once()

    environment.analyze.assert_not_called()


def test_successful_skill_gap_analysis(environment):
    async def analyze_after_reservation(**kwargs):
        environment.quota.reserve_attempt.assert_called_once()

        return environment.report

    environment.analyze.side_effect = analyze_after_reservation

    render(environment)

    environment.quota.read_quota.assert_called_once_with(
        user_key="test-private-user-key",
        config=environment.config,
    )

    environment.quota.reserve_attempt.assert_called_once_with(
        user_key="test-private-user-key",
        config=environment.config,
    )

    environment.analyze.assert_awaited_once_with(
        resume=SAMPLE_RESUME.strip(),
        job_description=SAMPLE_JOB_DESCRIPTION.strip(),
        config=environment.config,
        safety_identifier="test-safety-identifier",
    )

    assert environment.st.session_state[skill_gap_ui.REPORT_KEY] is environment.report

    assert (
        environment.st.session_state[skill_gap_ui.USER_KEY] == "test-private-user-key"
    )

    environment.st.success.assert_called_once()

    environment.session_report.assert_called_once()


@pytest.mark.parametrize(
    "error",
    [
        PublicInputRejectedError("Submitted content rejected"),
        RuntimeError("Private provider diagnostic information"),
    ],
)
def test_provider_failure_preserves_cost_controls(
    environment,
    error,
):
    environment.analyze.side_effect = error

    render(environment)

    environment.quota.reserve_attempt.assert_called_once()

    environment.analyze.assert_awaited_once()

    environment.st.error.assert_called_once()

    assert skill_gap_ui.REPORT_KEY not in environment.st.session_state

    message = environment.st.error.call_args.args[0]

    assert str(error) not in message

    assert "counted" in message


def test_different_account_clears_previous_report(
    environment,
):
    environment.st.session_state.update(
        {
            skill_gap_ui.USER_KEY: "previous-account",
            skill_gap_ui.REPORT_KEY: environment.report,
            (
                f"{skill_gap_ui.SESSION_PREFIX}resume_text"
            ): "Previous account's private resume",
        }
    )

    environment.st.button.return_value = False

    render(environment)

    assert skill_gap_ui.REPORT_KEY not in environment.st.session_state

    assert (
        f"{skill_gap_ui.SESSION_PREFIX}resume_text" not in environment.st.session_state
    )

    assert (
        environment.st.session_state[skill_gap_ui.USER_KEY] == "test-private-user-key"
    )

    assert_no_analysis(environment)


def test_pdf_failure_does_not_prevent_other_exports(
    environment,
    monkeypatch,
):
    environment.st.columns.return_value = (
        MagicMock(),
        MagicMock(),
        MagicMock(),
    )

    pdf = MagicMock(side_effect=ValueError("Unsupported PDF characters"))

    docx = MagicMock(return_value=b"word-document")

    markdown = MagicMock(return_value="# Skill Gap Analysis Report")

    monkeypatch.setattr(
        skill_gap_ui,
        "create_skill_gap_pdf",
        pdf,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "create_skill_gap_docx",
        docx,
    )

    monkeypatch.setattr(
        skill_gap_ui,
        "build_skill_gap_report",
        markdown,
    )

    skill_gap_ui.render_downloads(
        environment.report,
        is_demo=True,
    )

    environment.st.warning.assert_called_once()

    assert environment.st.download_button.call_count == 2

    docx.assert_called_once_with(
        environment.report,
        is_demo=True,
    )

    markdown.assert_called_once_with(
        environment.report,
        is_demo=True,
    )

    file_names = [
        call.kwargs["file_name"]
        for call in (environment.st.download_button.call_args_list)
    ]

    assert file_names == [
        "sample_skill_gap_analysis.docx",
        "sample_skill_gap_analysis.md",
    ]


def test_clear_session_preserves_other_workspaces(
    environment,
):
    environment.st.session_state.update(
        {
            skill_gap_ui.REPORT_KEY: environment.report,
            skill_gap_ui.USER_KEY: "previous-user",
            "platform_navigation": "Career Assistance",
            "career_tool_navigation": "Skill Gap Analysis",
            "public_resume_optimization_report": "Resume report",
            "public_interview_report": "Interview report",
        }
    )

    skill_gap_ui.clear_session()

    assert skill_gap_ui.REPORT_KEY not in environment.st.session_state

    assert skill_gap_ui.USER_KEY not in environment.st.session_state

    assert (
        environment.st.session_state["public_resume_optimization_report"]
        == "Resume report"
    )

    assert environment.st.session_state["public_interview_report"] == "Interview report"

    assert environment.st.session_state["platform_navigation"] == "Career Assistance"
