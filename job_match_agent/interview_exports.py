"""Downloadable interview preparation reports."""

import re
from collections import Counter
from html import escape
from io import BytesIO
from pathlib import Path

import reportlab

from docx import Document
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate

from .interview_preparation import (
    EXPECTED_CATEGORY_COUNTS,
    InterviewPreparationReport,
)

DOCUMENT_TITLE = "Interview Preparation Report"

CATEGORY_LABELS = {
    "technical": "Technical",
    "behavioral": "Behavioral",
    "hr": "HR and Motivation",
    "skill_gap": "Skill Gap and Clarification",
}

ANSWER_MODE_LABELS = {
    "experience": "Experience-based",
    "conceptual": "Conceptual",
    "clarification": "Clarification required",
}

PDF_BODY_FONT = "InterviewBody"
PDF_BOLD_FONT = "InterviewBold"


def clean_text(value: str) -> str:
    """Normalize whitespace for document rendering."""

    return " ".join(value.split())


def escape_markdown(value: str) -> str:
    """Protect dynamic text from Markdown interpretation."""

    value = re.sub(
        r"([\\`*_{}\[\]<>#|!~&+-])",
        r"\\\1",
        clean_text(value),
    )

    return re.sub(
        r"^(\d+)([.)])(?=\s)",
        r"\1\\\2",
        value,
    )


def build_report_blocks(
    report: InterviewPreparationReport,
    *,
    is_demo: bool = False,
) -> list[tuple[str, str]]:
    """Create a common document structure for all export formats."""

    report = InterviewPreparationReport.model_validate_json(report.model_dump_json())

    categories = Counter(item.category for item in report.questions)

    if categories != EXPECTED_CATEGORY_COUNTS:
        raise ValueError("The interview report has an invalid category distribution.")

    blocks = [
        ("title", DOCUMENT_TITLE),
        (
            "body",
            (
                "Manually authored fictional demonstration. "
                "No OpenAI API request was made."
                if is_demo
                else "AI-generated interview preparation guidance."
            ),
        ),
        ("heading", "Overall Preparation Guidance"),
        ("body", report.overall_guidance),
    ]

    for index, item in enumerate(
        report.questions,
        start=1,
    ):
        blocks.extend(
            [
                (
                    "heading",
                    f"Question {index} - " f"{CATEGORY_LABELS[item.category]}",
                ),
                ("question", item.question),
                (
                    "body",
                    "Why this question may be asked: " + item.why_asked,
                ),
                (
                    "body",
                    "Answer mode: " + ANSWER_MODE_LABELS[item.answer_mode],
                ),
                ("subheading", "Suggested Answer"),
                ("body", item.suggested_answer),
            ]
        )

        if item.star_framework is not None:
            framework = item.star_framework

            blocks.append(("subheading", "STAR Framework"))

            for label, value in (
                ("Situation", framework.situation),
                ("Task", framework.task),
                ("Action", framework.action),
                ("Result", framework.result),
            ):
                blocks.append(("bullet", f"{label}: {value}"))

        blocks.append(("subheading", "Supporting Resume Evidence"))

        if item.resume_evidence:
            for evidence in item.resume_evidence:
                blocks.append(("bullet", evidence))
        else:
            blocks.append(
                (
                    "body",
                    "No specific resume excerpt is associated " "with this answer.",
                )
            )

        blocks.extend(
            [
                ("subheading", "Preparation Tip"),
                ("body", item.preparation_tip),
            ]
        )

    blocks.append(("heading", "Preparation Recommendations"))

    for recommendation in report.preparation_recommendations:
        blocks.append(("bullet", recommendation))

    blocks.extend(
        [
            ("heading", "Important Notice"),
            (
                "body",
                "Review all suggested answers before using them. "
                "Verify technical explanations and replace any "
                "uncertain details with your actual experience. "
                "Do not claim qualifications or achievements "
                "that you cannot substantiate. "
                "This report does not guarantee interview success.",
            ),
        ]
    )

    return [(kind, clean_text(value)) for kind, value in blocks]


def build_interview_report(
    report: InterviewPreparationReport,
    *,
    is_demo: bool = False,
) -> str:
    """Generate a portable Markdown interview guide."""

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


def register_pdf_fonts() -> None:
    """Register bundled TrueType fonts for readable PDF rendering."""

    font_directory = Path(reportlab.__file__).resolve().parent / "fonts"

    fonts = (
        (PDF_BODY_FONT, "Vera.ttf"),
        (PDF_BOLD_FONT, "VeraBd.ttf"),
    )

    for font_name, file_name in fonts:
        if font_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(
                TTFont(
                    font_name,
                    str(font_directory / file_name),
                )
            )


def build_pdf_styles() -> dict:
    """Create professional styles for multipage interview reports."""

    return {
        "title": ParagraphStyle(
            name="InterviewTitle",
            fontName=PDF_BOLD_FONT,
            fontSize=21,
            leading=27,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=16,
            keepWithNext=True,
        ),
        "heading": ParagraphStyle(
            name="InterviewHeading",
            fontName=PDF_BOLD_FONT,
            fontSize=14,
            leading=19,
            textColor=colors.HexColor("#0F766E"),
            spaceBefore=16,
            spaceAfter=8,
            keepWithNext=True,
        ),
        "subheading": ParagraphStyle(
            name="InterviewSubheading",
            fontName=PDF_BOLD_FONT,
            fontSize=11,
            leading=15,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=8,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "question": ParagraphStyle(
            name="InterviewQuestion",
            fontName=PDF_BOLD_FONT,
            fontSize=11,
            leading=16,
            spaceAfter=8,
            textColor=colors.HexColor("#0F172A"),
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            name="InterviewText",
            fontName=PDF_BODY_FONT,
            fontSize=10,
            leading=15,
            spaceAfter=8,
            textColor=colors.HexColor("#1F2937"),
        ),
        "bullet": ParagraphStyle(
            name="InterviewBullet",
            fontName=PDF_BODY_FONT,
            fontSize=10,
            leading=15,
            leftIndent=12,
            firstLineIndent=-8,
            spaceAfter=5,
            textColor=colors.HexColor("#1F2937"),
        ),
    }


def validate_pdf_characters(
    text: str,
    font_name: str,
) -> None:
    """Reject unsupported characters rather than silently losing text."""

    font = pdfmetrics.getFont(font_name)

    unsupported = {
        character for character in text if ord(character) not in font.face.charWidths
    }

    if unsupported:
        raise ValueError(
            "Some characters cannot be displayed by the PDF font. "
            "Please use the Word or Markdown export."
        )


def draw_pdf_footer(canvas, document) -> None:
    """Add a footer and page number."""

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
        "AI Interview Preparation",
    )

    canvas.drawRightString(
        page_width - 0.75 * inch,
        0.35 * inch,
        f"Page {canvas.getPageNumber()}",
    )

    canvas.restoreState()


def create_interview_preparation_pdf(
    report: InterviewPreparationReport,
    *,
    is_demo: bool = False,
) -> bytes:
    """Generate a multipage PDF interview preparation guide."""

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


def create_interview_preparation_docx(
    report: InterviewPreparationReport,
    *,
    is_demo: bool = False,
) -> bytes:
    """Generate an editable Word interview preparation guide."""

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
            document.add_heading(value, level=0)

        elif kind == "heading":
            document.add_heading(value, level=1)

        elif kind == "subheading":
            document.add_heading(value, level=2)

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

    section.footer.paragraphs[0].text = (
        "AI Interview Preparation | Human review required"
    )

    buffer = BytesIO()

    document.save(buffer)

    return buffer.getvalue()
