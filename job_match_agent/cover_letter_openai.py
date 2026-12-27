"""Constrained OpenAI workflow for cover letter generation."""

from openai import AsyncOpenAI

from .agent_core import MODEL_NAME
from .cover_letter import (
    COVER_LETTER_INSTRUCTIONS,
    CoverLetterReport,
    CoverLetterTone,
    build_cover_letter_request,
    validate_cover_letter,
)
from .public_analysis import PublicAnalysisConfig
from .public_openai import PublicInputRejectedError

MAX_COVER_LETTER_OUTPUT_TOKENS = 2500


async def run_public_cover_letter_generation(
    *,
    resume: str,
    job_description: str,
    tone: CoverLetterTone = "professional",
    config: PublicAnalysisConfig,
    safety_identifier: str,
) -> CoverLetterReport:
    """Screen, generate, and validate a tailored cover letter.

    The public interface must verify authentication and reserve
    a shared quota attempt before calling this function.
    """

    if not config.enabled or not config.is_ready:
        raise RuntimeError("Public cover letter generation is not configured.")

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

    request = build_cover_letter_request(
        resume=resume,
        job_description=job_description,
        tone=tone,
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
                    "content": COVER_LETTER_INSTRUCTIONS,
                },
                {
                    "role": "user",
                    "content": request,
                },
            ],
            text_format=CoverLetterReport,
            max_output_tokens=min(
                config.max_output_tokens,
                MAX_COVER_LETTER_OUTPUT_TOKENS,
            ),
            store=False,
            safety_identifier=safety_identifier,
        )

        if response.status != "completed":
            raise RuntimeError("Cover letter generation did not complete successfully.")

        if response.output_parsed is None:
            raise RuntimeError("OpenAI returned no valid cover letter report.")

        return validate_cover_letter(
            response.output_parsed.model_dump_json(),
            resume,
        )

    finally:
        await client.close()
