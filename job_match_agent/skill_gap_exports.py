"""Downloadable skill gap analysis and development roadmap reports."""

from html import escape
from io import BytesIO

from docx import Document
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate

from .interview_exports import (
    build_pdf_styles,
    clean_text,
    escape_markdown,
    register_pdf_fonts,
    validate_pdf_characters,
)

from .skill_gap import (
    EXPECTED_MILESTONES,
    SkillGapReport,
    get_skill_priority,
    summarize_skill_statuses,
    summarize_skill_priorities,
)

DOCUMENT_TITLE = "Skill Gap Analysis Report"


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
    "high": "High",
    "medium": "Medium",
    "maintain": "Maintain",
}


MILESTONE_LABELS = {
    "30_days": "Days 1-30",
    "60_days": "Days 31-60",
    "90_days": "Days 61-90",
}


def build_report_blocks(
    report: SkillGapReport,
    *,
    is_demo: bool = False,
) -> list[tuple[str, str]]:
    """Create a common document structure for all export formats."""

    report = SkillGapReport.model_validate_json(report.model_dump_json())

    milestones = tuple(stage.milestone for stage in report.roadmap)

    if milestones != EXPECTED_MILESTONES:
        raise ValueError(
            "The roadmap milestones must appear " "in chronological order."
        )

    status_summary = summarize_skill_statuses(report)

    priority_summary = summarize_skill_priorities(report)

    blocks = [
        ("title", DOCUMENT_TITLE),
        (
            "body",
            (
                "Manually authored fictional demonstration. "
                "No OpenAI API request was made."
                if is_demo
                else "AI-generated skill development guidance."
            ),
        ),
        ("heading", "Overall Guidance"),
        ("body", report.overall_guidance),
        ("heading", "Skill Assessment Summary"),
        (
            "bullet",
            f"Total assessed skills: {len(report.skills)}",
        ),
    ]

    for status, count in status_summary.items():
        blocks.append(
            (
                "bullet",
                f"{STATUS_LABELS[status]}: {count}",
            )
        )

    blocks.append(("heading", "Development Priorities"))

    for priority, count in priority_summary.items():
        blocks.append(
            (
                "bullet",
                f"{PRIORITY_LABELS[priority]}: {count}",
            )
        )

    blocks.extend(
        [
            (
                "body",
                "Priorities are calculated using deterministic "
                "rules based on skill importance and evidence status.",
            ),
            (
                "body",
                "Not documented means that supporting evidence "
                "was not found in the submitted resume. It does "
                "not establish that the candidate lacks the skill.",
            ),
            (
                "heading",
                "Detailed Skill Assessments",
            ),
        ]
    )

    for index, assessment in enumerate(
        report.skills,
        start=1,
    ):
        priority = get_skill_priority(assessment)

        blocks.extend(
            [
                (
                    "subheading",
                    f"Skill {index}: {assessment.skill}",
                ),
                (
                    "body",
                    "Importance: " + IMPORTANCE_LABELS[assessment.importance],
                ),
                (
                    "body",
                    "Evidence status: " + STATUS_LABELS[assessment.status],
                ),
                (
                    "body",
                    "Development priority: " + PRIORITY_LABELS[priority],
                ),
                (
                    "question",
                    "Job Description Evidence",
                ),
                (
                    "body",
                    assessment.requirement_evidence,
                ),
                (
                    "question",
                    "Supporting Resume Evidence",
                ),
            ]
        )

        if assessment.resume_evidence:
            for evidence in assessment.resume_evidence:
                blocks.append(("bullet", evidence))

        else:
            blocks.append(
                (
                    "body",
                    "No supporting evidence was found.",
                )
            )

        blocks.extend(
            [
                ("question", "Assessment Explanation"),
                ("body", assessment.explanation),
            ]
        )

    blocks.append(("heading", "90-Day Development Roadmap"))

    for stage in report.roadmap:
        blocks.extend(
            [
                (
                    "subheading",
                    MILESTONE_LABELS[stage.milestone],
                ),
                (
                    "body",
                    "Objective: " + stage.objective,
                ),
            ]
        )

        for index, activity in enumerate(
            stage.activities,
            start=1,
        ):
            blocks.extend(
                [
                    (
                        "question",
                        f"Activity {index}",
                    ),
                    (
                        "body",
                        "Target skills: " + ", ".join(activity.target_skills),
                    ),
                    (
                        "body",
                        "Learning activity: " + activity.activity,
                    ),
                    (
                        "body",
                        "Completion criterion: " + activity.completion_criterion,
                    ),
                ]
            )

    blocks.append(("heading", "Clarification Questions"))

    if report.clarification_questions:
        for question in report.clarification_questions:
            blocks.append(("bullet", question))

    else:
        blocks.append(
            (
                "body",
                "No additional clarification questions " "were provided.",
            )
        )

    blocks.extend(
        [
            (
                "heading",
                "Important Notice",
            ),
            (
                "body",
                "Review every assessment against your actual "
                "experience and the target job description. "
                "The development roadmap is guidance, not "
                "a guarantee of proficiency, certification, "
                "job readiness, or employment. "
                "Learning requirements and available resources "
                "should be verified independently.",
            ),
            (
                "body",
                "Do not claim skills or achievements that " "you cannot substantiate.",
            ),
        ]
    )

    return [(kind, clean_text(value)) for kind, value in blocks]


def build_skill_gap_report(
    report: SkillGapReport,
    *,
    is_demo: bool = False,
) -> str:
    """Generate a portable Markdown skill development guide."""

    blocks = build_report_blocks(
        report,
        is_demo=is_demo,
    )

    lines = []

    for kind, value in blocks:
        safe_value = escape_markdown(value)

        if kind == "title":
            lines.append(f"# {safe_value}")

        elif kind == "heading":
            lines.append(f"## {safe_value}")

        elif kind == "subheading":
            lines.append(f"### {safe_value}")

        elif kind == "question":
            lines.append(f"**{safe_value}**")

        elif kind == "bullet":
            lines.append(f"- {safe_value}")

        else:
            lines.append(safe_value)

    return "\n\n".join(lines) + "\n"


def draw_pdf_footer(canvas, document) -> None:
    """Add a professional footer and page number."""

    page_width, _ = LETTER

    canvas.saveState()

    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))

    canvas.line(
        0.75 * inch,
        0.55 * inch,
        page_width - 0.75 * inch,
        0.55 * inch,
    )

    canvas.setFont("Helvetica", 8)

    canvas.setFillColor(colors.HexColor("#64748B"))

    canvas.drawString(
        0.75 * inch,
        0.35 * inch,
        "AI Skill Gap Analysis",
    )

    canvas.drawRightString(
        page_width - 0.75 * inch,
        0.35 * inch,
        f"Page {canvas.getPageNumber()}",
    )

    canvas.restoreState()


def create_skill_gap_pdf(
    report: SkillGapReport,
    *,
    is_demo: bool = False,
) -> bytes:
    """Generate a professional multipage PDF report."""

    blocks = build_report_blocks(
        report,
        is_demo=is_demo,
    )

    register_pdf_fonts()

    styles = build_pdf_styles()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=DOCUMENT_TITLE,
        author="AI Research & Career Assistant",
    )

    story = []

    for kind, value in blocks:
        style = styles[kind]

        if kind == "bullet":
            value = "- " + value

        validate_pdf_characters(
            value,
            style.fontName,
        )

        story.append(
            Paragraph(
                escape(value, quote=False),
                style,
            )
        )

    document.build(
        story,
        onFirstPage=draw_pdf_footer,
        onLaterPages=draw_pdf_footer,
    )

    return buffer.getvalue()


def create_skill_gap_docx(
    report: SkillGapReport,
    *,
    is_demo: bool = False,
) -> bytes:
    """Generate an editable Word skill development report."""

    blocks = build_report_blocks(
        report,
        is_demo=is_demo,
    )

    document = Document()

    document.core_properties.title = DOCUMENT_TITLE

    section = document.sections[0]

    section.page_width = Inches(8.5)
    section.page_height = Inches(11)

    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    normal = document.styles["Normal"]

    normal.font.name = "Arial"
    normal.font.size = Pt(11)

    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.15

    for level in (1, 2):
        heading = document.styles[f"Heading {level}"]

        heading.font.name = "Arial"

        heading.font.color.rgb = RGBColor.from_string("0F766E")

    for kind, value in blocks:
        if kind == "title":
            document.add_heading(
                value,
                level=0,
            )

        elif kind == "heading":
            document.add_heading(
                value,
                level=1,
            )

        elif kind == "subheading":
            document.add_heading(
                value,
                level=2,
            )

        elif kind == "question":
            paragraph = document.add_paragraph()

            paragraph.add_run(value).bold = True

            paragraph.paragraph_format.keep_with_next = True

        elif kind == "bullet":
            document.add_paragraph(
                value,
                style="List Bullet",
            )

        else:
            document.add_paragraph(value)

    section.footer.paragraphs[0].text = "AI Skill Gap Analysis | Human review required"

    buffer = BytesIO()

    document.save(buffer)

    return buffer.getvalue()
