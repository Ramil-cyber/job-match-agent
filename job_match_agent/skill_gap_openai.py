"""Constrained OpenAI workflow for skill gap analysis."""

from openai import AsyncOpenAI

from .agent_core import MODEL_NAME
from .public_analysis import PublicAnalysisConfig
from .public_openai import PublicInputRejectedError
from .skill_gap import (
    SKILL_GAP_INSTRUCTIONS,
    SkillGapReport,
    build_skill_gap_request,
    validate_skill_gap_report,
)

MAX_SKILL_GAP_OUTPUT_TOKENS = 3000


async def run_public_skill_gap_analysis(
    *,
    resume: str,
    job_description: str,
    config: PublicAnalysisConfig,
    safety_identifier: str,
) -> SkillGapReport:
    """Screen, generate, and validate skill development guidance.

    The public interface must verify authentication and reserve
    a shared quota attempt before calling this function.
    """

    if not config.enabled or not config.is_ready:
        raise RuntimeError("Public skill gap analysis is not configured.")

    if not safety_identifier.strip():
        raise ValueError("A safety identifier is required.")

    resume = resume.strip()
    job_description = job_description.strip()

    if not resume:
        raise ValueError("Resume text is required.")

    if not job_description:
        raise ValueError("Job description is required.")

    if len(resume) > config.max_resume_characters:
        raise ValueError("Resume exceeds the allowed character limit.")

    if len(job_description) > config.max_job_characters:
        raise ValueError("Job description exceeds the allowed character limit.")

    request = build_skill_gap_request(
        resume=resume,
        job_description=job_description,
    )

    client = AsyncOpenAI(
        api_key=config.openai_api_key,
        timeout=90.0,
        max_retries=0,
    )

    try:
        moderation = await client.moderations.create(
            model="omni-moderation-latest",
            input=request,
        )

        if len(moderation.results) != 1:
            raise RuntimeError("Safety screening returned an invalid result.")

        if moderation.results[0].flagged:
            raise PublicInputRejectedError("The submitted text could not be processed.")

        response = await client.responses.parse(
            model=MODEL_NAME,
            input=[
                {
                    "role": "system",
                    "content": (
                        SKILL_GAP_INSTRUCTIONS + "\n\nKeep the report concise. "
                        "Normally prioritize four to eight "
                        "distinct, relevant skills when supported "
                        "by the job description. "
                        "Do not invent skills to reach a target count. "
                        "Assess up to twelve skills only when necessary. "
                        "Use short, exact source excerpts. "
                        "Keep assessment explanations concise. "
                        "Focus on practical, affordable learning "
                        "activities and measurable completion criteria. "
                        "Include all three roadmap milestones. "
                        "Address every assessed skill gap. "
                        "Do not assume that missing resume evidence "
                        "proves a lack of experience. "
                        "Recommend local or free learning alternatives "
                        "where practical. "
                        "Do not guarantee employment or skill mastery."
                    ),
                },
                {
                    "role": "user",
                    "content": request,
                },
            ],
            text_format=SkillGapReport,
            max_output_tokens=min(
                config.max_output_tokens,
                MAX_SKILL_GAP_OUTPUT_TOKENS,
            ),
            store=False,
            safety_identifier=safety_identifier,
        )

        if response.status != "completed":
            raise RuntimeError("Skill gap analysis did not complete successfully.")

        if response.output_parsed is None:
            raise RuntimeError("OpenAI returned no valid skill gap report.")

        return validate_skill_gap_report(
            response.output_parsed.model_dump_json(),
            resume,
            job_description,
        )

    finally:
        await client.close()
