"""Constrained OpenAI workflow for resume optimization."""

from openai import AsyncOpenAI

from .agent_core import MODEL_NAME
from .public_analysis import PublicAnalysisConfig
from .public_openai import PublicInputRejectedError
from .resume_optimization import (
    RESUME_OPTIMIZATION_INSTRUCTIONS,
    ResumeOptimizationReport,
    build_resume_optimization_request,
    validate_resume_optimization,
)

MAX_RESUME_OUTPUT_TOKENS = 2500


async def run_public_resume_optimization(
    *,
    resume: str,
    job_description: str = "",
    config: PublicAnalysisConfig,
    safety_identifier: str,
) -> ResumeOptimizationReport:
    """Screen, optimize, and validate a resume submission.

    The public interface must verify authentication and reserve
    a shared quota attempt before calling this function.
    """

    if not config.enabled or not config.is_ready:
        raise RuntimeError("Public resume optimization is not configured.")

    if not safety_identifier.strip():
        raise ValueError("A safety identifier is required.")

    resume = resume.strip()
    job_description = job_description.strip()

    if not resume:
        raise ValueError("Resume text is required.")

    if len(resume) > config.max_resume_characters:
        raise ValueError("Resume exceeds the allowed character limit.")

    if len(job_description) > config.max_job_characters:
        raise ValueError("Job description exceeds the allowed character limit.")

    request = build_resume_optimization_request(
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
                    "content": RESUME_OPTIMIZATION_INSTRUCTIONS
                    + (
                        "\nKeep recommendations concise. "
                        "Prioritize the five most useful bullet rewrites. "
                        "If no target job is supplied, leave keyword_gaps empty."
                    ),
                },
                {
                    "role": "user",
                    "content": request,
                },
            ],
            text_format=ResumeOptimizationReport,
            max_output_tokens=min(
                config.max_output_tokens,
                MAX_RESUME_OUTPUT_TOKENS,
            ),
            store=False,
            safety_identifier=safety_identifier,
        )

        if response.status != "completed":
            raise RuntimeError("Resume optimization did not complete successfully.")

        if response.output_parsed is None:
            raise RuntimeError("OpenAI returned no valid optimization report.")

        return validate_resume_optimization(
            response.output_parsed.model_dump_json(),
            resume,
        )

    finally:
        await client.close()
