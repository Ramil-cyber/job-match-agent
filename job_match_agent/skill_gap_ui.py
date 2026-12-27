"""Protected Streamlit interface for skill gap analysis."""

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
from .public_openai import PublicInputRejectedError
from .skill_gap import (
    SkillGapReport,
    get_skill_priority,
    summarize_skill_priorities,
    summarize_skill_statuses,
)
from .skill_gap_demo import (
    SAMPLE_JOB_DESCRIPTION,
    SAMPLE_RESUME,
    evaluate_saved_skill_gap_example,
    load_saved_skill_gap_example,
)
from .skill_gap_exports import (
    build_skill_gap_report,
    create_skill_gap_docx,
    create_skill_gap_pdf,
)
from .skill_gap_openai import run_public_skill_gap_analysis
from .streamlit_inputs import render_document_input
from .streamlit_ui import (
    render_hero,
    render_section_header,
    render_workflow_steps,
)

SESSION_PREFIX = "public_skill_gap_"

REPORT_KEY = f"{SESSION_PREFIX}report"
USER_KEY = f"{SESSION_PREFIX}user"


STATUS_LABELS = {
    "demonstrated": "Demonstrated",
    "partial": "Partially demonstrated",
    "not_documented": "Not documented",
}

IMPORTANCE_LABELS = {
    "required": "Required",
    "preferred": "Preferred",
}

PRIORITY_LABELS = {
    "high": "High priority",
    "medium": "Medium priority",
    "maintain": "Maintain existing skill",
}

MILESTONE_LABELS = {
    "30_days": "Days 1–30",
    "60_days": "Days 31–60",
    "90_days": "Days 61–90",
}


def auth_is_configured() -> bool:
    """Check whether public authentication is configured."""

    try:
        auth_settings = st.secrets["auth"]

    except (FileNotFoundError, KeyError):
        return False

    return auth_settings_are_valid(auth_settings)


def clear_session() -> None:
    """Remove only skill gap analysis session state."""

    for key in list(st.session_state):
        if isinstance(key, str) and key.startswith(SESSION_PREFIX):
            st.session_state.pop(key, None)


def sign_out() -> None:
    """Clear private skill gap data before signing out."""

    clear_session()

    st.logout()


def render_downloads(
    report: SkillGapReport,
    *,
    is_demo: bool = False,
) -> None:
    """Provide independent in-memory report downloads."""

    st.divider()
    st.subheader("Export your development roadmap")

    st.caption(
        "Keep a portable copy of your assessment " "and track your learning progress."
    )

    file_prefix = "sample_skill_gap_analysis" if is_demo else "skill_gap_analysis"

    widget_prefix = "sample_skill_gap" if is_demo else f"{SESSION_PREFIX}download"

    formats = (
        (
            "PDF",
            "pdf",
            "application/pdf",
            create_skill_gap_pdf,
        ),
        (
            "Word",
            "docx",
            (
                "application/vnd.openxmlformats-"
                "officedocument.wordprocessingml.document"
            ),
            create_skill_gap_docx,
        ),
        (
            "Markdown",
            "md",
            "text/markdown",
            build_skill_gap_report,
        ),
    )

    columns = st.columns(len(formats))

    for column, export_format in zip(columns, formats):
        label, extension, mime, exporter = export_format

        with column:
            try:
                data = exporter(
                    report,
                    is_demo=is_demo,
                )

            except Exception:
                st.warning(f"{label} export is temporarily unavailable.")

                continue

            st.download_button(
                label=f"Download {label}",
                data=data,
                file_name=f"{file_prefix}.{extension}",
                mime=mime,
                key=f"{widget_prefix}_{extension}",
                on_click="ignore",
                width="stretch",
                icon=":material/download:",
            )


def render_skill_summary(
    report: SkillGapReport,
) -> None:
    """Display descriptive skill and priority counts."""

    statuses = summarize_skill_statuses(report)
    priorities = summarize_skill_priorities(report)

    st.subheader("Skill assessment overview")

    columns = st.columns(3)

    columns[0].metric(
        "Demonstrated",
        statuses["demonstrated"],
    )

    columns[1].metric(
        "Partially demonstrated",
        statuses["partial"],
    )

    columns[2].metric(
        "Not documented",
        statuses["not_documented"],
    )

    st.caption(
        "Not documented means that sufficient evidence "
        "was not found in the submitted resume. It does "
        "not necessarily mean that you lack the skill."
    )

    st.subheader("Development priorities")

    columns = st.columns(3)

    columns[0].metric(
        "High priority",
        priorities["high"],
    )

    columns[1].metric(
        "Medium priority",
        priorities["medium"],
    )

    columns[2].metric(
        "Maintain",
        priorities["maintain"],
    )

    st.caption(
        "These are descriptive counts of assessed skills, "
        "not artificial ATS scores or hiring probabilities."
    )


def render_skill_assessments(
    report: SkillGapReport,
) -> None:
    """Display individual assessments and source evidence."""

    st.subheader("Detailed skill assessments")

    for index, assessment in enumerate(
        report.skills,
        start=1,
    ):
        priority = get_skill_priority(assessment)

        with st.container(border=True):
            st.markdown(f"#### Skill {index}")
            st.text(assessment.skill)

            status_label = STATUS_LABELS[assessment.status]
            importance_label = IMPORTANCE_LABELS[assessment.importance]
            priority_label = PRIORITY_LABELS[priority]

            if assessment.status == "demonstrated":
                st.success(status_label)

            elif assessment.status == "partial":
                st.warning(status_label)

            else:
                st.info(status_label)

            st.caption(f"{importance_label} qualification · " f"{priority_label}")

            st.markdown("**Job description evidence**")
            st.text(assessment.requirement_evidence)

            st.markdown("**Resume evidence**")

            if assessment.resume_evidence:
                for evidence in assessment.resume_evidence:
                    st.text(f"• {evidence}")

            else:
                st.caption(
                    "No supporting evidence was found " "in the submitted resume."
                )

            st.markdown("**Assessment explanation**")
            st.text(assessment.explanation)


def render_roadmap(
    report: SkillGapReport,
) -> None:
    """Display the chronological development roadmap."""

    render_section_header(
        eyebrow="Personalized development plan",
        title="Your 90-day learning roadmap",
        description=(
            "Focus on relevant capabilities, build practical "
            "experience, and demonstrate measurable progress."
        ),
    )

    for stage in report.roadmap:
        with st.container(border=True):
            st.subheader(MILESTONE_LABELS[stage.milestone])

            st.markdown("**Learning objective**")
            st.text(stage.objective)

            for index, activity in enumerate(
                stage.activities,
                start=1,
            ):
                st.markdown(f"##### Learning activity {index}")

                st.markdown("**Target skills**")
                st.text(", ".join(activity.target_skills))

                st.markdown("**Recommended activity**")
                st.text(activity.activity)

                st.markdown("**Completion criterion**")
                st.text(activity.completion_criterion)

                if index < len(stage.activities):
                    st.divider()

    st.caption(
        "The roadmap is a suggested development plan. "
        "Completion does not guarantee employment "
        "or professional proficiency."
    )


def render_report(
    report: SkillGapReport,
    *,
    is_demo: bool = False,
) -> None:
    """Display and export a validated skill gap report."""

    st.divider()

    render_section_header(
        eyebrow=("Fictional demonstration" if is_demo else "Your skill gap analysis"),
        title="Build your professional development plan",
        description=(
            "Understand your documented strengths, identify "
            "development priorities, and plan practical "
            "learning activities."
        ),
    )

    with st.container(border=True):
        st.subheader("Overall guidance")
        st.text(report.overall_guidance)

    render_skill_summary(report)

    render_skill_assessments(report)

    render_roadmap(report)

    with st.container(border=True):
        st.subheader("Questions to clarify your experience")

        if report.clarification_questions:
            for question in report.clarification_questions:
                st.text(f"• {question}")

        else:
            st.info("No additional clarification questions " "were recommended.")

    render_downloads(
        report,
        is_demo=is_demo,
    )

    st.caption(
        "Human review is required. Verify skill assessments "
        "against the original documents and adapt learning "
        "activities to your circumstances."
    )


def render_demo() -> None:
    """Display a fictional example without an API request."""

    with st.expander("Explore a fictional example — no sign-in or API call"):
        st.caption(
            "This manually authored fictional demonstration "
            "illustrates the expected assessment and "
            "development roadmap."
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

        report = load_saved_skill_gap_example()

        results = evaluate_saved_skill_gap_example(report)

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
            "These checks evaluate one manually authored "
            "fictional example, not the general accuracy "
            "of the AI model."
        )

        render_report(
            report,
            is_demo=True,
        )


def render_session_report() -> None:
    """Display the current verified user's session report."""

    report = st.session_state.get(REPORT_KEY)

    if report is not None:
        render_report(report)


def render_skill_gap_analysis(
    config: PublicAnalysisConfig | None,
) -> None:
    """Render the protected skill gap analysis workspace."""

    render_hero(
        eyebrow="AI-powered professional development",
        title="Identify your skill gaps.",
        highlighted_title="Build your next 90 days.",
        description=(
            "Compare your documented experience with a "
            "target role, prioritize missing capabilities, "
            "and create a practical learning roadmap."
        ),
        badges=(
            "Evidence-grounded assessment",
            "90-day development roadmap",
            "Protected AI workflow",
        ),
    )

    render_demo()

    if config is None or not config.enabled or not config.is_ready:
        clear_session()

        st.info("Live skill gap analysis is currently unavailable.")

        return

    if not auth_is_configured():
        clear_session()

        st.error(
            "Skill gap analysis remains safely disabled "
            "until authentication is configured."
        )

        return

    if not st.user.is_logged_in:
        clear_session()

        st.info(
            "Sign in with Google to generate a personalized "
            "skill development roadmap."
        )

        st.button(
            "Sign in with Google",
            key=f"{SESSION_PREFIX}login",
            on_click=st.login,
            type="primary",
            width="stretch",
        )

        return

    issuer = getattr(st.user, "iss", None)
    subject = getattr(st.user, "sub", None)
    email_verified = getattr(
        st.user,
        "email_verified",
        False,
    )

    verified = email_verified is True or (
        isinstance(email_verified, str) and email_verified.strip().lower() == "true"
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
            key=f"{SESSION_PREFIX}invalid_account_logout",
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

    display_name = str(
        getattr(
            st.user,
            "name",
            "Verified user",
        )
    ).strip()

    account_column.text(f"Signed in as {display_name or 'Verified user'}")

    logout_column.button(
        "Sign out",
        key=f"{SESSION_PREFIX}logout",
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
        "All live Career Assistance AI tools share the "
        "same per-account, daily, and overall usage limits."
    )

    if not current_quota.allowed:
        st.warning("The available analysis limit has been reached.")

        render_session_report()

        return

    render_workflow_steps(
        (
            (
                "Add your resume",
                "Provide your documented experience.",
            ),
            (
                "Add a target role",
                "Include the complete job description.",
            ),
            (
                "Review your roadmap",
                "Prioritize skills and plan your development.",
            ),
        )
    )

    st.info(
        "Privacy: Use fictional or carefully redacted "
        "information. Submitted document text is sent "
        "to OpenAI for analysis and is not saved to "
        "shared files by this application."
    )

    resume_column, job_column = st.columns(2)

    with resume_column:
        with st.container(border=True):
            st.markdown("#### 1 · Resume")

            st.caption(
                "Include relevant skills, education, "
                "projects, and professional experience."
            )

            resume_input = render_document_input(
                "Resume",
                key_prefix=f"{SESSION_PREFIX}resume",
                max_characters=config.max_resume_characters,
                paste_placeholder="Paste your resume here.",
            )

    with job_column:
        with st.container(border=True):
            st.markdown("#### 2 · Target job description")

            st.caption("Include required and preferred " "qualifications.")

            job_input = render_document_input(
                "Job Description",
                key_prefix=f"{SESSION_PREFIX}job",
                max_characters=config.max_job_characters,
                paste_placeholder=("Paste the target job description here."),
            )

    with st.container(border=True):
        st.markdown("#### 3 · Review and analyze")

        privacy_confirmed = st.checkbox(
            "I confirm that I removed sensitive personal "
            "information and understand that submitted "
            "text will be sent to OpenAI.",
            key=f"{SESSION_PREFIX}privacy_confirmed",
        )

        st.caption(
            "Each submitted analysis reserves one "
            "shared attempt before any OpenAI request."
        )

        submitted = st.button(
            "Generate development roadmap",
            key=f"{SESSION_PREFIX}submit",
            type="primary",
            width="stretch",
            icon=":material/auto_awesome:",
        )

    if submitted:
        resume = resume_input.text.strip()
        job_description = job_input.text.strip()

        if resume_input.error or job_input.error:
            st.error("Resolve the document upload error first.")

        elif not resume:
            st.error("Please provide your resume.")

        elif not job_description:
            st.error("Please provide the target job description.")

        elif len(resume) > config.max_resume_characters:
            st.error("The resume exceeds the character limit.")

        elif len(job_description) > config.max_job_characters:
            st.error("The job description exceeds the " "character limit.")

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
                    (f"{reservation.user_remaining}/" f"{config.user_limit}"),
                )

                if not reservation.allowed:
                    st.warning("No analysis attempts are available.")

                else:
                    try:
                        with st.spinner(
                            "Assessing skills and building "
                            "your development roadmap...",
                            show_time=True,
                        ):
                            report = asyncio.run(
                                run_public_skill_gap_analysis(
                                    resume=resume,
                                    job_description=job_description,
                                    config=config,
                                    safety_identifier=(
                                        build_safety_identifier(user_key)
                                    ),
                                )
                            )

                        st.session_state[REPORT_KEY] = report

                        st.success(
                            "Skill gap analysis complete. "
                            f"{reservation.user_remaining} "
                            "shared account attempt(s) remain."
                        )

                    except PublicInputRejectedError:
                        st.error(
                            "The submitted content could not "
                            "be processed. This attempt "
                            "was counted."
                        )

                    except Exception:
                        st.error(
                            "Skill gap analysis could not "
                            "be completed. This attempt was "
                            "counted to preserve reliable "
                            "cost controls."
                        )

    render_session_report()
