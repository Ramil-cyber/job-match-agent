"""Tests for the protected cover letter interface."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from job_match_agent import cover_letter_ui
from job_match_agent.cover_letter_demo import (
    SAMPLE_RESUME,
    SAMPLE_JOB_DESCRIPTION,
    load_saved_cover_letter_example,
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

    mock_st.selectbox.return_value = "professional"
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

    report = load_saved_cover_letter_example()

    generate = AsyncMock(return_value=report)

    auth = MagicMock(return_value=True)

    demo = MagicMock()
    session_report = MagicMock()

    monkeypatch.setattr(
        cover_letter_ui,
        "st",
        mock_st,
    )

    monkeypatch.setattr(
        cover_letter_ui,
        "auth_is_configured",
        auth,
    )

    monkeypatch.setattr(
        cover_letter_ui,
        "SupabaseQuotaClient",
        quota_factory,
    )

    monkeypatch.setattr(
        cover_letter_ui,
        "render_document_input",
        document_input,
    )

    monkeypatch.setattr(
        cover_letter_ui,
        "run_public_cover_letter_generation",
        generate,
    )

    monkeypatch.setattr(
        cover_letter_ui,
        "render_hero",
        MagicMock(),
    )

    monkeypatch.setattr(
        cover_letter_ui,
        "render_workflow_steps",
        MagicMock(),
    )

    monkeypatch.setattr(
        cover_letter_ui,
        "render_demo",
        demo,
    )

    monkeypatch.setattr(
        cover_letter_ui,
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

    cover_letter_ui.render_cover_letter_generator(config)

    environment.demo.assert_called_once()
    environment.quota_factory.assert_not_called()
    environment.generate.assert_not_awaited()


def test_missing_authentication(environment):
    environment.auth.return_value = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota_factory.assert_not_called()
    environment.generate.assert_not_awaited()


def test_signed_out_user(environment):
    environment.st.user.is_logged_in = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota_factory.assert_not_called()
    environment.generate.assert_not_awaited()


def test_unverified_user(environment):
    environment.st.user.email_verified = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota_factory.assert_not_called()
    environment.generate.assert_not_awaited()


def test_missing_user_subject(environment):
    environment.st.user.sub = None

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota_factory.assert_not_called()
    environment.generate.assert_not_awaited()


def test_quota_service_unavailable(environment):
    environment.quota.read_quota.side_effect = QuotaServiceError("Quota unavailable")

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_account_quota_denied(environment):
    environment.quota.read_quota.return_value.allowed = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_privacy_confirmation_required(environment):
    environment.st.checkbox.return_value = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_empty_resume_rejected(environment):
    environment.resume_input.text = ""

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_empty_job_description_rejected(environment):
    environment.job_input.text = ""

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_document_upload_error(environment):
    environment.resume_input.error = "Invalid document"

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


@pytest.mark.parametrize(
    "document",
    ["resume_input", "job_input"],
)
def test_character_limit(environment, document):
    getattr(environment, document).text = "x" * 10001

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_unsupported_tone(environment):
    environment.st.selectbox.return_value = "unsupported"

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_reservation_denied(environment):
    environment.quota.reserve_attempt.return_value.allowed = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_called_once()
    environment.generate.assert_not_awaited()


def test_reservation_failure(environment):
    environment.quota.reserve_attempt.side_effect = QuotaServiceError(
        "Reservation failed"
    )

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.generate.assert_not_awaited()


def test_successful_generation(environment):
    def generate_report(**kwargs):
        environment.quota.reserve_attempt.assert_called_once()

        return environment.report

    environment.generate.side_effect = generate_report

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.generate.assert_awaited_once()

    assert (
        environment.st.session_state[cover_letter_ui.REPORT_KEY] == environment.report
    )

    arguments = environment.generate.call_args.kwargs

    assert arguments["resume"] == SAMPLE_RESUME.strip()

    assert arguments["job_description"] == SAMPLE_JOB_DESCRIPTION.strip()

    assert arguments["tone"] == "professional"
    assert arguments["safety_identifier"]


@pytest.mark.parametrize(
    "tone",
    ["confident", "concise"],
)
def test_selected_tone(environment, tone):
    environment.st.selectbox.return_value = tone

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.generate.assert_awaited_once()

    assert environment.generate.call_args.kwargs["tone"] == tone


def test_no_generation_without_submission(environment):
    environment.st.button.return_value = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.generate.assert_not_awaited()


def test_rejected_input_counts_attempt(environment):
    environment.generate.side_effect = PublicInputRejectedError("Rejected input")

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_called_once()
    environment.generate.assert_awaited_once()

    assert cover_letter_ui.REPORT_KEY not in environment.st.session_state


def test_generation_failure_does_not_retry(environment):
    environment.generate.side_effect = RuntimeError("Provider failure")

    cover_letter_ui.render_cover_letter_generator(environment.config)

    environment.quota.reserve_attempt.assert_called_once()
    environment.generate.assert_awaited_once()

    assert cover_letter_ui.REPORT_KEY not in environment.st.session_state


def test_previous_user_report_is_removed(environment):
    environment.st.session_state.update(
        {
            cover_letter_ui.USER_KEY: "different-user",
            cover_letter_ui.REPORT_KEY: environment.report,
            cover_letter_ui.APPLICANT_NAME_KEY: "Previous user",
        }
    )

    environment.st.button.return_value = False

    cover_letter_ui.render_cover_letter_generator(environment.config)

    assert cover_letter_ui.REPORT_KEY not in environment.st.session_state

    assert cover_letter_ui.APPLICANT_NAME_KEY not in environment.st.session_state

    environment.generate.assert_not_awaited()


def test_disabled_feature_clears_previous_report(environment):
    environment.st.session_state[cover_letter_ui.REPORT_KEY] = environment.report

    cover_letter_ui.render_cover_letter_generator(None)

    assert cover_letter_ui.REPORT_KEY not in environment.st.session_state

    environment.generate.assert_not_awaited()


def test_clear_session_preserves_other_workspaces(environment):
    environment.st.session_state.update(
        {
            cover_letter_ui.REPORT_KEY: environment.report,
            cover_letter_ui.USER_KEY: "test-user",
            "platform_navigation": "Career Assistance",
            "public_resume_optimization_report": "existing-report",
        }
    )

    cover_letter_ui.clear_session()

    assert cover_letter_ui.REPORT_KEY not in environment.st.session_state

    assert environment.st.session_state["platform_navigation"] == "Career Assistance"

    assert (
        environment.st.session_state["public_resume_optimization_report"]
        == "existing-report"
    )
