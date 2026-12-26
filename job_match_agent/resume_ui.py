"""Protected Streamlit interface for resume optimization."""

import asyncio

import streamlit as st

from .public_analysis import (
    PublicAnalysisConfig,
    PublicAnalysisConfigurationError,
    QuotaServiceError,
    SupabaseQuotaClient,
    auth_settings_are_valid,
    build_private_user_key,
    build_safety_identifier,
)

from .resume_exports import (
    build_resume_report,
    create_resume_optimization_pdf,
)


from .resume_demo import (
    SAMPLE_RESUME,
    SAMPLE_JOB_DESCRIPTION,
    load_saved_resume_example,
    evaluate_saved_resume_example,
)

from .public_openai import PublicInputRejectedError
from .resume_openai import run_public_resume_optimization
from .resume_optimization import ResumeOptimizationReport
from .streamlit_inputs import render_document_input
from .streamlit_ui import (
    render_hero,
    render_section_header,
    render_workflow_steps,
)

REPORT_KEY = "public_resume_optimization_report"
USER_KEY = "public_resume_optimization_user"


def auth_is_configured() -> bool:
    """Check whether Google authentication is configured."""

    try:
        auth_settings = st.secrets["auth"]
    except (FileNotFoundError, KeyError):
        return False

    return auth_settings_are_valid(auth_settings)


def clear_report() -> None:
    """Remove the previous report and associated user identity."""

    st.session_state.pop(REPORT_KEY, None)
    st.session_state.pop(USER_KEY, None)


def render_report(
    report: ResumeOptimizationReport,
    *,
    is_demo: bool = False,
) -> None:
    """Display and export a validated resume optimization report."""

    st.divider()

    render_section_header(
        eyebrow=("Fictional demonstration" if is_demo else "Your optimization results"),
        title="Resume recommendations",
        description=(
            "Review each suggestion carefully before "
            "incorporating it into your resume."
        ),
    )

    with st.container(border=True):
        st.subheader("Overall feedback")
        st.text(report.overall_feedback)

    sections = (
        ("Resume strengths", report.strengths),
        (
            "Recommended improvements",
            report.recommended_improvements,
        ),
    )

    for title, items in sections:
        with st.container(border=True):
            st.subheader(title)

            for item in items:
                st.text(f"• {item}")

    st.subheader("Suggested bullet rewrites")

    if not report.bullet_rewrites:
        st.info("No bullet rewrites were recommended.")

    for index, rewrite in enumerate(
        report.bullet_rewrites,
        start=1,
    ):
        with st.container(border=True):
            st.markdown(f"#### Improvement {index}")

            original_column, improved_column = st.columns(2)

            with original_column:
                st.markdown("**Original wording**")
                st.text(rewrite.original)

            with improved_column:
                st.markdown("**Suggested wording**")
                st.text(rewrite.improved)

            st.markdown("**Why this helps**")
            st.text(rewrite.explanation)

    with st.container(border=True):
        st.subheader("Keyword gaps")

        if report.keyword_gaps:
            for gap in report.keyword_gaps:
                st.text(f"• {gap}")
        else:
            st.info(
                "No keyword gaps were reported, or no target "
                "job description was provided."
            )

    with st.container(border=True):
        st.subheader("Questions to clarify your experience")

        for question in report.clarification_questions:
            st.text(f"• {question}")

    st.divider()
    st.subheader("Export report")

    file_prefix = "sample_resume_optimization" if is_demo else "resume_optimization"

    markdown_report = build_resume_report(
        report,
        is_demo=is_demo,
    )

    pdf_report = create_resume_optimization_pdf(
        report,
        is_demo=is_demo,
    )

    pdf_column, markdown_column = st.columns(2)

    with pdf_column:
        st.download_button(
            label="Download PDF",
            data=pdf_report,
            file_name=f"{file_prefix}.pdf",
            mime="application/pdf",
            key=f"{file_prefix}_pdf",
            on_click="ignore",
            icon=":material/picture_as_pdf:",
            width="stretch",
        )

    with markdown_column:
        st.download_button(
            label="Download Markdown",
            data=markdown_report,
            file_name=f"{file_prefix}.md",
            mime="text/markdown",
            key=f"{file_prefix}_markdown",
            on_click="ignore",
            icon=":material/download:",
            width="stretch",
        )

    st.caption(
        "Recommendations require human review. "
        "Verify every suggested qualification and achievement."
    )


def render_session_report() -> None:
    """Display the current user's session-only report."""

    report = st.session_state.get(REPORT_KEY)

    if report is not None:
        render_report(report)


def render_resume_optimization(
    config: PublicAnalysisConfig | None,
) -> None:
    """Render the protected resume optimization workspace."""

    render_hero(
        eyebrow="AI-powered resume assistance",
        title="Strengthen your resume.",
        highlighted_title="Showcase your real experience.",
        description=(
            "Improve professional wording, highlight achievements, "
            "and align your resume with career opportunities "
            "without inventing qualifications."
        ),
        badges=(
            "Evidence-grounded",
            "Protected AI workflow",
            "PDF · DOCX · TXT",
        ),
    )

    with st.expander("Explore a fictional example — no sign-in or API call"):
        st.caption(
            "This manually authored example demonstrates the "
            "expected report format and evidence-grounding rules."
        )

        st.subheader("Sample resume")
        st.code(SAMPLE_RESUME, language=None)

        st.subheader("Sample job description")
        st.code(SAMPLE_JOB_DESCRIPTION, language=None)

        example_report = load_saved_resume_example()

        results = evaluate_saved_resume_example(example_report)

        st.metric(
            "Offline quality checks passed",
            f"{sum(results.values())}/{len(results)}",
        )

        for check, passed in results.items():
            if passed:
                st.success(check)
            else:
                st.error(check)

        st.caption(
            "These checks evaluate one manually authored fictional "
            "example, not the general accuracy of the AI model."
        )

        render_report(example_report, is_demo=True)

    if config is None or not config.enabled or not config.is_ready:
        clear_report()

        st.info("Live resume optimization is currently unavailable.")

        return

    if not auth_is_configured():
        clear_report()

        st.error(
            "Resume optimization remains safely disabled "
            "until authentication is configured."
        )

        return

    if not st.user.is_logged_in:
        clear_report()

        st.info("Sign in with Google to use resume optimization.")

        st.button(
            "Sign in with Google",
            on_click=st.login,
            type="primary",
            width="stretch",
        )

        return

    issuer = str(getattr(st.user, "iss", "")).strip()
    subject = str(getattr(st.user, "sub", "")).strip()
    email_verified = getattr(st.user, "email_verified", False)

    if not issuer or not subject or email_verified not in (True, "true", "True"):
        clear_report()

        st.error("The signed-in account could not be verified.")

        st.button(
            "Sign out",
            on_click=st.logout,
            width="stretch",
        )

        return

    user_key = build_private_user_key(
        issuer=issuer,
        subject=subject,
        salt=config.user_hash_salt,
    )

    if st.session_state.get(USER_KEY) != user_key:
        clear_report()

        st.session_state[USER_KEY] = user_key

    account_column, logout_column = st.columns([3, 1])

    display_name = str(getattr(st.user, "name", "Verified user")).strip()

    account_column.text(f"Signed in as {display_name or 'Verified user'}")

    logout_column.button(
        "Sign out",
        on_click=st.logout,
        width="stretch",
    )

    try:
        quota_client = SupabaseQuotaClient(
            supabase_url=config.supabase_url,
            secret_key=config.supabase_secret_key,
        )

        current_quota = quota_client.read_quota(
            user_key=user_key,
            config=config,
        )

    except (
        PublicAnalysisConfigurationError,
        QuotaServiceError,
    ):
        st.error(
            "The usage-limit service is temporarily "
            "unavailable. No OpenAI request was made."
        )

        render_session_report()
        return

    st.metric(
        "Shared AI analyses remaining",
        f"{current_quota.user_remaining}/{config.user_limit}",
    )

    st.caption(
        "Job Match Agent and Resume Optimization share "
        "the same account, daily, and overall usage limits."
    )

    if not current_quota.allowed:
        st.warning("The available analysis limit has been reached.")

        render_session_report()
        return

    render_workflow_steps(
        (
            (
                "Add your resume",
                "Paste text or upload a supported document.",
            ),
            (
                "Add a target role",
                "Optionally provide a job description.",
            ),
            (
                "Review recommendations",
                "Verify suggested changes before using them.",
            ),
        )
    )

    st.info(
        "Privacy: Use fictional or carefully redacted information. "
        "Submitted document text is sent to OpenAI for analysis "
        "and is not saved to shared files by this application."
    )

    with st.container(border=True):
        st.markdown("#### 1 · Resume")

        resume_input = render_document_input(
            "Resume",
            key_prefix="optimization_resume",
            max_characters=config.max_resume_characters,
            paste_placeholder="Paste a resume here.",
        )

    use_target_role = st.checkbox(
        "Optimize my resume for a specific job",
        key="optimization_use_target_role",
    )

    job_description = ""
    job_input_error = False

    if use_target_role:
        with st.container(border=True):
            st.markdown("#### 2 · Target job description")

            job_input = render_document_input(
                "Job Description",
                key_prefix="optimization_job",
                max_characters=config.max_job_characters,
                paste_placeholder=("Paste the target job description here."),
            )

            job_description = job_input.text.strip()
            job_input_error = bool(job_input.error)

    with st.container(border=True):
        st.markdown("#### 3 · Review and optimize")

        privacy_confirmed = st.checkbox(
            "I confirm that I removed sensitive personal "
            "information and understand that submitted "
            "text will be sent to OpenAI.",
            key="optimization_privacy_confirmed",
        )

        st.caption(
            "Each submitted optimization reserves one shared "
            "analysis attempt before any OpenAI request."
        )

        submitted = st.button(
            "Optimize resume",
            key="public_optimize_resume",
            type="primary",
            width="stretch",
            icon=":material/auto_awesome:",
        )

    if submitted:
        resume_text = resume_input.text.strip()

        if resume_input.error or job_input_error:
            st.error("Resolve the document upload error first.")

        elif not resume_text:
            st.error("Please provide your resume.")

        elif len(resume_text) > config.max_resume_characters:
            st.error("The resume exceeds the character limit.")

        elif use_target_role and not job_description:
            st.error("Please provide the target job description.")

        elif len(job_description) > config.max_job_characters:
            st.error("The job description exceeds the character limit.")

        elif not privacy_confirmed:
            st.error("Please confirm the privacy notice first.")

        else:
            st.session_state[REPORT_KEY] = None

            try:
                reservation = quota_client.reserve_attempt(
                    user_key=user_key,
                    config=config,
                )

            except (
                PublicAnalysisConfigurationError,
                QuotaServiceError,
            ):
                st.error(
                    "The usage-limit service is temporarily "
                    "unavailable. No OpenAI request was made."
                )

            else:
                if not reservation.allowed:
                    st.warning("No analysis attempts are available.")

                else:
                    try:
                        with st.spinner(
                            "Optimizing your resume...",
                            show_time=True,
                        ):
                            report = asyncio.run(
                                run_public_resume_optimization(
                                    resume=resume_text,
                                    job_description=job_description,
                                    config=config,
                                    safety_identifier=(
                                        build_safety_identifier(user_key)
                                    ),
                                )
                            )

                        st.session_state[REPORT_KEY] = report

                        st.success(
                            "Resume optimization complete. "
                            f"{reservation.user_remaining} "
                            "shared account attempt(s) remain."
                        )

                    except PublicInputRejectedError:
                        st.error(
                            "The submitted content could not be "
                            "processed. This attempt was counted."
                        )

                    except Exception:
                        st.error(
                            "Resume optimization could not be "
                            "completed. This attempt was counted "
                            "to preserve reliable cost controls."
                        )

    render_session_report()
