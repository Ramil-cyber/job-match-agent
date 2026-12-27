"""Protected Streamlit interface for interview preparation."""

import asyncio

import streamlit as st

from .interview_demo import (
    SAMPLE_RESUME,
    SAMPLE_JOB_DESCRIPTION,
    load_saved_interview_example,
    evaluate_saved_interview_example,
)
from .interview_exports import (
    CATEGORY_LABELS,
    ANSWER_MODE_LABELS,
    escape_markdown,
    build_interview_report,
    create_interview_preparation_pdf,
    create_interview_preparation_docx,
)
from .interview_openai import (
    run_public_interview_preparation,
)
from .interview_preparation import (
    InterviewPreparationReport,
)
from .public_analysis import (
    PublicAnalysisConfig,
    PublicAnalysisConfigurationError,
    QuotaServiceError,
    SupabaseQuotaClient,
    auth_settings_are_valid,
    build_private_user_key,
    build_safety_identifier,
)
from .public_openai import PublicInputRejectedError
from .streamlit_inputs import render_document_input
from .streamlit_ui import (
    render_hero,
    render_section_header,
    render_workflow_steps,
)

SESSION_PREFIX = "public_interview_"
REPORT_KEY = f"{SESSION_PREFIX}report"
USER_KEY = f"{SESSION_PREFIX}user"


def auth_is_configured() -> bool:
    """Check whether Google authentication is configured."""

    try:
        auth_settings = st.secrets["auth"]

    except (FileNotFoundError, KeyError):
        return False

    return auth_settings_are_valid(auth_settings)


def clear_session() -> None:
    """Remove interview preparation data from the session."""

    for key in list(st.session_state.keys()):
        if key.startswith(SESSION_PREFIX):
            st.session_state.pop(key, None)


def sign_out() -> None:
    """Clear interview data before signing out."""

    clear_session()

    st.logout()


def render_downloads(
    report: InterviewPreparationReport,
    *,
    is_demo: bool = False,
) -> None:
    """Provide downloadable interview preparation guides."""

    st.markdown("#### Export your interview preparation guide")

    st.caption(
        "Download the questions, suggested answers, supporting "
        "evidence, STAR frameworks, and preparation recommendations."
    )

    file_prefix = "sample_interview_preparation" if is_demo else "interview_preparation"

    formats = (
        (
            "Download PDF",
            "pdf",
            "application/pdf",
            create_interview_preparation_pdf,
        ),
        (
            "Download Word",
            "docx",
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document",
            create_interview_preparation_docx,
        ),
        (
            "Download Markdown",
            "md",
            "text/markdown",
            build_interview_report,
        ),
    )

    columns = st.columns(len(formats))

    for column, file_format in zip(columns, formats):
        label, extension, mime_type, exporter = file_format

        with column:
            try:
                document = exporter(
                    report,
                    is_demo=is_demo,
                )

            except Exception:
                st.warning(
                    f"{extension.upper()} export is unavailable. "
                    "Please try another format."
                )

                continue

            st.download_button(
                label=label,
                data=document,
                file_name=f"{file_prefix}.{extension}",
                mime=mime_type,
                key=f"{file_prefix}_{extension}_download",
                on_click="ignore",
                width="stretch",
                icon=":material/download:",
            )


def render_safe_text(text: str) -> None:
    """Display dynamic text without interpreting embedded markup."""

    st.markdown(escape_markdown(text))


def render_report(
    report: InterviewPreparationReport,
    *,
    is_demo: bool = False,
) -> None:
    """Display a structured interview preparation report."""

    render_section_header(
        eyebrow=(
            "Fictional demonstration"
            if is_demo
            else "Your interview preparation results"
        ),
        title="Prepare for your next interview",
        description=(
            "Review personalized questions, practice your answers, "
            "and verify every experience-based statement."
        ),
    )

    columns = st.columns(4)

    counts = {
        category: sum(item.category == category for item in report.questions)
        for category in CATEGORY_LABELS
    }

    for column, (category, label) in zip(
        columns,
        CATEGORY_LABELS.items(),
    ):
        column.metric(label, counts[category])

    with st.container(border=True):
        st.subheader("Overall preparation guidance")

        render_safe_text(report.overall_guidance)

    for index, item in enumerate(
        report.questions,
        start=1,
    ):
        with st.container(border=True):
            st.caption(
                f"Question {index} of {len(report.questions)}"
                f" · {CATEGORY_LABELS[item.category]}"
            )

            st.subheader(item.question)

            st.markdown("**Why this question may be asked**")

            render_safe_text(item.why_asked)

            st.caption(f"Answer mode: " f"{ANSWER_MODE_LABELS[item.answer_mode]}")

            if item.answer_mode == "experience":
                st.success(
                    "Experience-based answer — review the "
                    "supporting resume evidence."
                )

            elif item.answer_mode == "conceptual":
                st.info(
                    "Conceptual answer — demonstrates theoretical "
                    "knowledge without claiming practical experience."
                )

            else:
                st.warning(
                    "Clarification required — personalize the "
                    "guidance using your actual experience."
                )

            st.markdown(
                "**Answer preparation guidance**"
                if item.answer_mode == "clarification"
                else "**Suggested interview answer**"
            )

            render_safe_text(item.suggested_answer)

            if item.star_framework is not None:
                st.markdown("**STAR framework**")

                framework = item.star_framework

                for label, value in (
                    ("Situation", framework.situation),
                    ("Task", framework.task),
                    ("Action", framework.action),
                    ("Result", framework.result),
                ):
                    st.markdown(f"**{label}**")

                    render_safe_text(value)

            elif item.category == "behavioral":
                st.caption(
                    "A complete STAR framework was not provided. "
                    "Prepare any missing details using a genuine "
                    "professional or academic example."
                )

            with st.expander(f"Supporting resume evidence · Question {index}"):
                if item.resume_evidence:
                    for evidence in item.resume_evidence:
                        st.markdown(f"- {escape_markdown(evidence)}")

                else:
                    st.caption(
                        "No specific resume excerpt is associated " "with this answer."
                    )

            st.markdown("**Preparation tip**")

            render_safe_text(item.preparation_tip)

    with st.container(border=True):
        st.subheader("Preparation recommendations")

        for recommendation in report.preparation_recommendations:
            st.markdown(f"- {escape_markdown(recommendation)}")

    render_downloads(
        report,
        is_demo=is_demo,
    )

    st.warning(
        "Human review is required. Verify factual claims, "
        "technical explanations, and personal experiences "
        "before using suggested interview answers."
    )


def render_demo() -> None:
    """Display the fictional example without an API request."""

    with st.expander("Explore a fictional example — no sign-in or API call"):
        st.caption(
            "This manually authored example demonstrates "
            "experience-based answers, conceptual explanations, "
            "clarification guidance, and evidence-grounded "
            "STAR frameworks."
        )

        st.subheader("Sample resume")

        st.code(
            SAMPLE_RESUME,
            language=None,
        )

        st.subheader("Sample job description")

        st.code(
            SAMPLE_JOB_DESCRIPTION,
            language=None,
        )

        report = load_saved_interview_example()

        results = evaluate_saved_interview_example(report)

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
            "These checks evaluate one fictional example, "
            "not the general accuracy of the AI model."
        )

        render_report(
            report,
            is_demo=True,
        )


def render_session_report() -> None:
    """Display the verified user's session-only interview report."""

    report = st.session_state.get(REPORT_KEY)

    if report is None:
        return

    st.divider()

    render_report(report)


def render_interview_preparation(
    config: PublicAnalysisConfig | None,
) -> None:
    """Render the protected interview preparation workspace."""

    render_hero(
        eyebrow="AI-powered interview preparation",
        title="Prepare with confidence.",
        highlighted_title="Answer with authenticity.",
        description=(
            "Practice personalized technical, behavioral, "
            "and HR interview questions using your actual "
            "professional and academic experience."
        ),
        badges=(
            "Evidence-grounded guidance",
            "STAR framework",
            "Technical and behavioral practice",
        ),
    )

    render_demo()

    if config is None or not config.enabled or not config.is_ready:
        clear_session()

        st.info("Live interview preparation is currently unavailable.")

        return

    if not auth_is_configured():
        clear_session()

        st.error(
            "Interview preparation remains safely disabled "
            "until authentication is configured."
        )

        return

    if not st.user.is_logged_in:
        clear_session()

        st.info(
            "Sign in with Google to generate personalized "
            "interview preparation guidance."
        )

        st.button(
            "Sign in with Google",
            on_click=st.login,
            type="primary",
            width="stretch",
        )

        return

    issuer = getattr(st.user, "iss", "")
    subject = getattr(st.user, "sub", "")

    email_verified = getattr(
        st.user,
        "email_verified",
        False,
    )

    verified = email_verified is True or (
        isinstance(email_verified, str) and email_verified.lower() == "true"
    )

    if (
        not isinstance(issuer, str)
        or not issuer.strip()
        or not isinstance(subject, str)
        or not subject.strip()
        or not verified
    ):
        clear_session()

        st.error("The signed-in account could not be verified.")

        st.button(
            "Sign out",
            on_click=sign_out,
            width="stretch",
        )

        return

    user_key = build_private_user_key(
        issuer=issuer.strip(),
        subject=subject.strip(),
        salt=config.user_hash_salt,
    )

    if st.session_state.get(USER_KEY) != user_key:
        clear_session()

        st.session_state[USER_KEY] = user_key

    account_column, logout_column = st.columns([3, 1])

    display_name = str(getattr(st.user, "name", "Verified user")).strip()

    account_column.text(f"Signed in as {display_name or 'Verified user'}")

    logout_column.button(
        "Sign out",
        on_click=sign_out,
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

    quota_metric = st.empty()

    quota_metric.metric(
        "Shared AI analyses remaining",
        f"{current_quota.user_remaining}/{config.user_limit}",
    )

    st.caption(
        "All implemented Career Assistance AI tools share "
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
                "Add the target role",
                "Provide the complete job description.",
            ),
            (
                "Practice your interview",
                "Review suggested answers and preparation tips.",
            ),
        )
    )

    st.info(
        "Privacy: Use fictional or carefully redacted information. "
        "Submitted document text is sent to OpenAI for analysis "
        "and is not saved to shared files by this application."
    )

    resume_column, job_column = st.columns(
        2,
        gap="large",
    )

    with resume_column, st.container(border=True):
        st.markdown("#### 1 · Resume")

        resume_input = render_document_input(
            "Resume",
            key_prefix=f"{SESSION_PREFIX}resume",
            max_characters=config.max_resume_characters,
            paste_placeholder="Paste a resume here.",
        )

    with job_column, st.container(border=True):
        st.markdown("#### 2 · Job description")

        job_input = render_document_input(
            "Job Description",
            key_prefix=f"{SESSION_PREFIX}job",
            max_characters=config.max_job_characters,
            paste_placeholder=("Paste the target job description here."),
        )

    with st.container(border=True):
        st.markdown("#### 3 · Review and prepare")

        st.caption(
            "Your preparation guide will include two technical "
            "questions, two behavioral questions, one HR question, "
            "and one skill-gap clarification question."
        )

        privacy_confirmed = st.checkbox(
            "I confirm that I removed sensitive personal "
            "information and understand that submitted "
            "text will be sent to OpenAI.",
            key=f"{SESSION_PREFIX}privacy_confirmed",
        )

        st.caption(
            "Each submitted request reserves one shared "
            "analysis attempt before any OpenAI request. "
            "The attempt remains counted if processing fails."
        )

        submitted = st.button(
            "Generate interview preparation guide",
            key=f"{SESSION_PREFIX}generate",
            type="primary",
            width="stretch",
            icon=":material/auto_awesome:",
        )

    if submitted:
        resume_text = resume_input.text.strip()

        job_description = job_input.text.strip()

        if resume_input.error or job_input.error:
            st.error("Resolve the document upload error first.")

        elif not resume_text:
            st.error("Please provide your resume.")

        elif not job_description:
            st.error("Please provide the target job description.")

        elif len(resume_text) > config.max_resume_characters:
            st.error("The resume exceeds the character limit.")

        elif len(job_description) > config.max_job_characters:
            st.error("The job description exceeds the character limit.")

        elif not privacy_confirmed:
            st.error("Please confirm the privacy notice first.")

        else:
            st.session_state.pop(REPORT_KEY, None)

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
                quota_metric.metric(
                    "Shared AI analyses remaining",
                    f"{reservation.user_remaining}/{config.user_limit}",
                )

                if not reservation.allowed:
                    st.warning("No analysis attempts are available.")

                else:
                    try:
                        with st.spinner(
                            "Preparing your personalized " "interview guide...",
                            show_time=True,
                        ):
                            report = asyncio.run(
                                run_public_interview_preparation(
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
                            "Interview preparation complete. "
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
                            "Interview preparation could not be "
                            "completed. This attempt was counted "
                            "to preserve reliable cost controls."
                        )

    render_session_report()
