"""Protected Streamlit interface for cover letter generation."""

import asyncio

import streamlit as st

from .cover_letter import (
    SUPPORTED_TONES,
    CoverLetterReport,
)
from .cover_letter_demo import (
    SAMPLE_RESUME,
    SAMPLE_JOB_DESCRIPTION,
    load_saved_cover_letter_example,
    evaluate_saved_cover_letter_example,
)
from .cover_letter_exports import (
    DEFAULT_SALUTATION,
    DEFAULT_CLOSING,
    MAX_APPLICANT_NAME_CHARACTERS,
    normalize_applicant_name,
    build_cover_letter_markdown,
    create_cover_letter_pdf,
    create_cover_letter_docx,
)
from .cover_letter_openai import (
    run_public_cover_letter_generation,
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

SESSION_PREFIX = "public_cover_letter_"
REPORT_KEY = f"{SESSION_PREFIX}report"
USER_KEY = f"{SESSION_PREFIX}user"
APPLICANT_NAME_KEY = f"{SESSION_PREFIX}applicant_name"


def auth_is_configured() -> bool:
    """Check whether Google authentication is configured."""

    try:
        auth_settings = st.secrets["auth"]

    except (FileNotFoundError, KeyError):
        return False

    return auth_settings_are_valid(auth_settings)


def clear_session() -> None:
    """Remove cover letter data from the current session."""

    for key in list(st.session_state.keys()):
        if key.startswith(SESSION_PREFIX):
            st.session_state.pop(key, None)


def sign_out() -> None:
    """Clear cover letter data before signing out."""

    clear_session()
    st.logout()


def render_downloads(
    report: CoverLetterReport,
    *,
    applicant_name: str = "",
    is_demo: bool = False,
) -> None:
    """Render downloadable cover letter documents."""

    st.markdown("#### Export your cover letter")

    st.caption(
        "Download a clean application-ready draft. "
        "Supporting evidence and review notes are not included "
        "in the exported letter."
    )

    file_prefix = "sample_cover_letter" if is_demo else "cover_letter"

    formats = (
        (
            "Download PDF",
            "pdf",
            "application/pdf",
            create_cover_letter_pdf,
        ),
        (
            "Download Word",
            "docx",
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document",
            create_cover_letter_docx,
        ),
        (
            "Download Markdown",
            "md",
            "text/markdown",
            build_cover_letter_markdown,
        ),
    )

    columns = st.columns(len(formats))

    for column, file_format in zip(columns, formats):
        label, extension, mime_type, exporter = file_format

        with column:
            try:
                document = exporter(
                    report,
                    applicant_name=applicant_name,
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


def render_cover_letter_report(
    report: CoverLetterReport,
    *,
    applicant_name: str = "",
    is_demo: bool = False,
) -> None:
    """Display the letter, evidence, review notes, and exports."""

    render_section_header(
        eyebrow=("Fictional demonstration" if is_demo else "Your generated result"),
        title="Cover letter preview",
        description=(
            "Review your draft and verify its accuracy "
            "before submitting a job application."
        ),
    )

    with st.container(border=True):
        st.text(DEFAULT_SALUTATION)

        for paragraph in report.paragraphs:
            st.text(paragraph.text)

        st.text(DEFAULT_CLOSING)
        st.text(normalize_applicant_name(applicant_name))

    with st.expander("Review supporting resume evidence"):
        st.caption(
            "Inspect the resume excerpts associated with "
            "each paragraph of the generated letter."
        )

        for index, paragraph in enumerate(
            report.paragraphs,
            start=1,
        ):
            st.markdown(f"**Paragraph {index}**")

            if paragraph.resume_evidence:
                for evidence in paragraph.resume_evidence:
                    st.text(f"• {evidence}")

            else:
                st.caption(
                    "No specific resume excerpt is associated "
                    "with this introductory or closing paragraph."
                )

    with st.expander("Review notes before submitting"):
        if report.review_notes:
            for note in report.review_notes:
                st.text(f"• {note}")

        else:
            st.caption("No additional review notes were provided.")

    render_downloads(
        report,
        applicant_name=applicant_name,
        is_demo=is_demo,
    )

    st.caption(
        "A validated structure and supporting excerpts do not "
        "guarantee factual accuracy. Human review is required."
    )


def render_demo() -> None:
    """Display the fictional example without calling OpenAI."""

    with st.expander("Explore a fictional example — no sign-in or API call"):
        st.caption(
            "This manually authored example demonstrates the "
            "expected cover letter structure, supporting evidence, "
            "and professional writing style."
        )

        st.subheader("Sample resume")
        st.code(SAMPLE_RESUME, language=None)

        st.subheader("Sample job description")
        st.code(SAMPLE_JOB_DESCRIPTION, language=None)

        report = load_saved_cover_letter_example()

        results = evaluate_saved_cover_letter_example(report)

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

        render_cover_letter_report(
            report,
            applicant_name="Alex Morgan",
            is_demo=True,
        )


def render_session_report() -> None:
    """Display the current verified user's session-only report."""

    report = st.session_state.get(REPORT_KEY)

    if report is None:
        return

    st.divider()

    applicant_name = st.text_input(
        "Name on your cover letter (optional)",
        key=APPLICANT_NAME_KEY,
        max_chars=MAX_APPLICANT_NAME_CHARACTERS,
        placeholder="Enter your name",
        help=(
            "Your name is added locally to the preview "
            "and downloadable documents. This field "
            "is not sent to OpenAI."
        ),
    )

    render_cover_letter_report(
        report,
        applicant_name=applicant_name,
    )


def render_cover_letter_generator(
    config: PublicAnalysisConfig | None,
) -> None:
    """Render the protected cover letter workspace."""

    render_hero(
        eyebrow="AI-powered career assistance",
        title="Tell your professional story.",
        highlighted_title="Make every application count.",
        description=(
            "Create tailored cover letters that connect your "
            "real experience with the requirements of your "
            "target role, without inventing qualifications."
        ),
        badges=(
            "Evidence-grounded writing",
            "Protected AI workflow",
            "PDF · Word · Markdown",
        ),
    )

    render_demo()

    if config is None or not config.enabled or not config.is_ready:
        clear_session()

        st.info("Live cover letter generation is currently unavailable.")

        return

    if not auth_is_configured():
        clear_session()

        st.error(
            "Cover letter generation remains safely disabled "
            "until authentication is configured."
        )

        return

    if not st.user.is_logged_in:
        clear_session()

        st.info("Sign in with Google to generate a personalized cover letter.")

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
        "Job Match Agent, Resume Optimization, and Cover Letter "
        "Generator share the same account, daily, and overall "
        "usage limits."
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
                "Review your letter",
                "Verify all claims and export your draft.",
            ),
        )
    )

    st.info(
        "Privacy: Use fictional or carefully redacted information. "
        "Submitted document text is sent to OpenAI for generation "
        "and is not saved to shared files by this application."
    )

    resume_column, job_column = st.columns(2, gap="large")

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
            paste_placeholder="Paste the target job description here.",
        )

    with st.container(border=True):
        st.markdown("#### 3 · Writing preferences")

        tone = st.selectbox(
            "Choose your writing tone",
            options=SUPPORTED_TONES,
            format_func=str.title,
            key=f"{SESSION_PREFIX}tone",
        )

        st.caption(
            "Professional: balanced and formal. "
            "Confident: achievement-focused without exaggeration. "
            "Concise: direct and economical."
        )

    with st.container(border=True):
        st.markdown("#### 4 · Review and generate")

        privacy_confirmed = st.checkbox(
            "I confirm that I removed sensitive personal "
            "information and understand that submitted "
            "text will be sent to OpenAI.",
            key=f"{SESSION_PREFIX}privacy_confirmed",
        )

        st.caption(
            "Each submitted generation reserves one shared "
            "analysis attempt before any OpenAI request. "
            "The attempt remains counted if processing fails."
        )

        submitted = st.button(
            "Generate cover letter",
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

        elif tone not in SUPPORTED_TONES:
            st.error("Please select a supported writing tone.")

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
                            "Preparing your personalized cover letter...",
                            show_time=True,
                        ):
                            report = asyncio.run(
                                run_public_cover_letter_generation(
                                    resume=resume_text,
                                    job_description=job_description,
                                    tone=tone,
                                    config=config,
                                    safety_identifier=(
                                        build_safety_identifier(user_key)
                                    ),
                                )
                            )

                        st.session_state[REPORT_KEY] = report

                        st.success(
                            "Cover letter generation complete. "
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
                            "Cover letter generation could not be "
                            "completed. This attempt was counted "
                            "to preserve reliable cost controls."
                        )

    render_session_report()
