"""Central catalog of AI assistance modules and tools."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolSpec:
    key: str
    name: str
    available: bool = False


@dataclass(frozen=True)
class ModuleSpec:
    key: str
    name: str
    description: str
    tools: tuple[ToolSpec, ...]


PLATFORM_MODULES = (
    ModuleSpec(
        key="career",
        name="Career Assistance",
        description=("Career planning and professional development."),
        tools=(
            ToolSpec(
                "job_match",
                "Job Match Agent",
                True,
            ),
            ToolSpec(
                "resume",
                "Resume Optimization",
                True,
            ),
            ToolSpec(
                "cover_letter",
                "Cover Letter Generator",
                True,
            ),
            ToolSpec(
                "interview",
                "Interview Preparation",
                True,
            ),
            ToolSpec(
                "skill_gap",
                "Skill Gap Analysis",
                True,
            ),
            ToolSpec(
                "job_comparison",
                "Multi-Job Comparison",
            ),
            ToolSpec(
                "tracker",
                "Application Tracker",
            ),
        ),
    ),
    ModuleSpec(
        key="data_science",
        name="Data Science Assistance",
        description=("Programming, analytics, and machine " "learning support."),
        tools=(
            ToolSpec(
                "coding",
                "Python and R Coding Assistant",
            ),
            ToolSpec(
                "data_quality",
                "Data Quality Analysis",
            ),
            ToolSpec(
                "statistics",
                "Statistical Analysis",
            ),
            ToolSpec(
                "ml",
                "Machine Learning Advisor",
            ),
            ToolSpec(
                "visualization",
                "Data Visualization Assistant",
            ),
        ),
    ),
    ModuleSpec(
        key="research",
        name="Research Assistance",
        description=("Academic research and methodology support."),
        tools=(
            ToolSpec(
                "literature",
                "Research Literature Assistant",
            ),
            ToolSpec(
                "methodology",
                "Research Methodology Assistant",
            ),
            ToolSpec(
                "documents",
                "Document Comparison",
            ),
        ),
    ),
)
