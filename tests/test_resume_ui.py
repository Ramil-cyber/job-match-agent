"""Offline security, quota, and interface tests for resume optimization."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from job_match_agent import resume_ui
from job_match_agent.public_analysis import QuotaServiceError
from job_match_agent.resume_optimization import (
    ResumeOptimizationReport,
)

SAMPLE_RESUME = "Built Python dashboards for monthly reporting."


@pytest.fixture
def environment(monkeypatch):
    config = SimpleNamespace(
        enabled=True,
        is_ready=True,
        user_limit=3,
        user_hash_salt="test-hash-salt-with-at-least-32-characters",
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

    mock_st.checkbox.side_effect = [False, True]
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

    document_input = MagicMock(
        return_value=SimpleNamespace(
            text=SAMPLE_RESUME,
            error=None,
        )
    )

    report = ResumeOptimizationReport(
        overall_feedback="Improve professional wording.",
        strengths=["Python experience."],
        recommended_improvements=["Clarify the audience."],
        bullet_rewrites=[],
        keyword_gaps=[],
        clarification_questions=[],
    )

    optimize = AsyncMock(return_value=report)
    auth = MagicMock(return_value=True)

    monkeypatch.setattr(
        resume_ui,
        "st",
        mock_st,
    )

    monkeypatch.setattr(
        resume_ui,
        "auth_is_configured",
        auth,
    )

    monkeypatch.setattr(
        resume_ui,
        "SupabaseQuotaClient",
        quota_factory,
    )

    monkeypatch.setattr(
        resume_ui,
        "render_document_input",
        document_input,
    )

    monkeypatch.setattr(
        resume_ui,
        "run_public_resume_optimization",
        optimize,
    )

    monkeypatch.setattr(
        resume_ui,
        "render_hero",
        MagicMock(),
    )

    monkeypatch.setattr(
        resume_ui,
        "render_section_header",
        MagicMock(),
    )

    monkeypatch.setattr(
        resume_ui,
        "render_workflow_steps",
        MagicMock(),
    )

    return SimpleNamespace(
        config=config,
        st=mock_st,
        quota=quota,
        quota_factory=quota_factory,
        document_input=document_input,
        optimize=optimize,
        auth=auth,
        report=report,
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

    resume_ui.render_resume_optimization(config)

    environment.quota_factory.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_missing_authentication(environment):
    environment.auth.return_value = False

    resume_ui.render_resume_optimization(environment.config)

    environment.quota_factory.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_signed_out_user(environment):
    environment.st.user.is_logged_in = False

    resume_ui.render_resume_optimization(environment.config)

    environment.quota_factory.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_unverified_user(environment):
    environment.st.user.email_verified = False

    resume_ui.render_resume_optimization(environment.config)

    environment.quota_factory.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_quota_service_unavailable(environment):
    environment.quota.read_quota.side_effect = QuotaServiceError("Quota unavailable")

    resume_ui.render_resume_optimization(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_account_quota_denied(environment):
    environment.quota.read_quota.return_value.allowed = False

    resume_ui.render_resume_optimization(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_privacy_confirmation_required(environment):
    environment.st.checkbox.side_effect = [False, False]

    resume_ui.render_resume_optimization(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_empty_resume_rejected(environment):
    environment.document_input.return_value.text = ""

    resume_ui.render_resume_optimization(environment.config)

    environment.quota.reserve_attempt.assert_not_called()
    environment.optimize.assert_not_awaited()


def test_reservation_denied(environment):
    environment.quota.reserve_attempt.return_value.allowed = False

    resume_ui.render_resume_optimization(environment.config)

    environment.quota.reserve_attempt.assert_called_once()
    environment.optimize.assert_not_awaited()


def test_reservation_failure(environment):
    environment.quota.reserve_attempt.side_effect = QuotaServiceError(
        "Reservation failed"
    )

    resume_ui.render_resume_optimization(environment.config)

    environment.optimize.assert_not_awaited()


def test_successful_optimization(environment):
    def generate_report(**kwargs):
        environment.quota.reserve_attempt.assert_called_once()
        return environment.report

    environment.optimize.side_effect = generate_report

    resume_ui.render_resume_optimization(environment.config)

    environment.optimize.assert_awaited_once()

    assert environment.st.session_state[resume_ui.REPORT_KEY] == environment.report

    environment.st.info.assert_any_call("No bullet rewrites were recommended.")


def test_optional_target_job(environment):
    environment.st.checkbox.side_effect = [True, True]

    environment.document_input.side_effect = [
        SimpleNamespace(
            text=SAMPLE_RESUME,
            error=None,
        ),
        SimpleNamespace(
            text="Python Data Analyst",
            error=None,
        ),
    ]

    resume_ui.render_resume_optimization(environment.config)

    environment.optimize.assert_awaited_once()

    assert (
        environment.optimize.call_args.kwargs["job_description"]
        == "Python Data Analyst"
    )


@pytest.mark.parametrize("is_demo", [False, True])
def test_report_without_rewrites_renders_correctly(
    environment,
    is_demo,
):
    resume_ui.render_report(
        environment.report,
        is_demo=is_demo,
    )

    environment.st.info.assert_any_call("No bullet rewrites were recommended.")

    environment.st.text.assert_any_call(environment.report.overall_feedback)

    environment.st.text.assert_any_call("• Python experience.")

    environment.st.text.assert_any_call("• Clarify the audience.")

    assert not any(
        call.args and call.args[0].startswith("#### Improvement ")
        for call in environment.st.markdown.call_args_list
    )

    assert environment.st.download_button.call_count == 2

    file_prefix = "sample_resume_optimization" if is_demo else "resume_optimization"

    filenames = {
        call.kwargs["file_name"]
        for call in environment.st.download_button.call_args_list
    }

    assert filenames == {
        f"{file_prefix}.pdf",
        f"{file_prefix}.md",
    }

    environment.quota_factory.assert_not_called()
    environment.quota.reserve_attempt.assert_not_called()
    environment.optimize.assert_not_awaited()
