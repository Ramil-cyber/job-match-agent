"""Constrained OpenAI workflow for interview preparation."""

from openai import AsyncOpenAI

from .agent_core import MODEL_NAME
from .public_analysis import PublicAnalysisConfig
from .public_openai import PublicInputRejectedError
from .interview_preparation import (
    INTERVIEW_PREPARATION_INSTRUCTIONS,
    InterviewPreparationReport,
    build_interview_preparation_request,
    validate_interview_preparation,
)

MAX_INTERVIEW_OUTPUT_TOKENS = 3000


async def run_public_interview_preparation(
    *,
    resume: str,
    job_description: str,
    config: PublicAnalysisConfig,
    safety_identifier: str,
) -> InterviewPreparationReport:
    """Screen, generate, and validate interview preparation guidance.

    The public interface must verify authentication and reserve
    a shared quota attempt before calling this function.
    """

    if not config.enabled or not config.is_ready:
        raise RuntimeError("Public interview preparation is not configured.")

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

    request = build_interview_preparation_request(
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
                        INTERVIEW_PREPARATION_INSTRUCTIONS
                        + "\n\nKeep the report concise. "
                        "Prioritize six useful interview questions. "
                        "Keep suggested spoken answers generally "
                        "within 60–100 words where practical. "
                        "Use short supporting excerpts and preparation tips. "
                        "For clarification answers, provide guidance "
                        "rather than invented first-person experience. "
                        "Do not invent missing STAR details. "
                        "Return null for the STAR framework whenever "
                        "the original evidence is insufficient."
                    ),
                },
                {
                    "role": "user",
                    "content": request,
                },
            ],
            text_format=InterviewPreparationReport,
            max_output_tokens=min(
                config.max_output_tokens,
                MAX_INTERVIEW_OUTPUT_TOKENS,
            ),
            store=False,
            safety_identifier=safety_identifier,
        )

        if response.status != "completed":
            raise RuntimeError("Interview preparation did not complete successfully.")

        if response.output_parsed is None:
            raise RuntimeError("OpenAI returned no valid interview preparation report.")

        return validate_interview_preparation(
            response.output_parsed.model_dump_json(),
            resume,
        )

    finally:
        await client.close()
