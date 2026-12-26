"""Downloadable resume optimization reports."""

import re

from .pdf_utils import create_job_match_pdf
from .resume_optimization import ResumeOptimizationReport


def clean_text(text: str, *, markdown: bool) -> str:
    """Normalize text and protect Markdown formatting."""

    text = " ".join(text.split())

    if markdown:
        text = re.sub(
            r"([\\`*_{}\[\]<>#|!~])",
            r"\\\1",
            text,
        )

    return text


def build_resume_report(
    report: ResumeOptimizationReport,
    *,
    is_demo: bool = False,
    markdown: bool = True,
) -> str:
    """Convert a structured optimization report into readable text."""

    def clean(value: str) -> str:
        return clean_text(value, markdown=markdown)

    lines = [
        "# Resume Optimization Report",
        "",
    ]

    if is_demo:
        lines.extend(
            [
                "Manually authored fictional demonstration.",
                "No OpenAI API request was made.",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "AI-generated resume recommendations.",
                "",
            ]
        )

    lines.extend(
        [
            "## Overall Feedback",
            clean(report.overall_feedback),
            "",
        ]
    )

    sections = (
        ("Resume Strengths", report.strengths),
        (
            "Recommended Improvements",
            report.recommended_improvements,
        ),
    )

    for title, items in sections:
        lines.append(f"## {title}")

        if items:
            lines.extend(f"- {clean(item)}" for item in items)
        else:
            lines.append("None reported.")

        lines.append("")

    lines.append("## Suggested Bullet Rewrites")

    if not report.bullet_rewrites:
        lines.append("No bullet rewrites recommended.")

    for index, rewrite in enumerate(
        report.bullet_rewrites,
        start=1,
    ):
        lines.extend(
            [
                "",
                f"**Improvement {index}**",
                "",
                f"**Original:** {clean(rewrite.original)}",
                "",
                f"**Improved:** {clean(rewrite.improved)}",
                "",
                f"**Explanation:** {clean(rewrite.explanation)}",
                "",
            ]
        )

    additional_sections = (
        ("Keyword Gaps", report.keyword_gaps),
        (
            "Clarification Questions",
            report.clarification_questions,
        ),
    )

    for title, items in additional_sections:
        lines.extend(["", f"## {title}"])

        if items:
            lines.extend(f"- {clean(item)}" for item in items)
        else:
            lines.append("None reported.")

    lines.extend(
        [
            "",
            "## Important Notice",
            (
                "Review all recommendations carefully. "
                "Do not include qualifications or achievements "
                "that you cannot substantiate."
            ),
        ]
    )

    return "\n".join(lines) + "\n"


def create_resume_optimization_pdf(
    report: ResumeOptimizationReport,
    *,
    is_demo: bool = False,
) -> bytes:
    """Generate a downloadable resume optimization PDF."""

    return create_job_match_pdf(
        build_resume_report(
            report,
            is_demo=is_demo,
            markdown=False,
        ),
        document_title="Resume Optimization Report",
    )
