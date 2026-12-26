"""Dashboard and navigation for the AI assistance platform."""

import streamlit as st

from .platform_catalog import PLATFORM_MODULES
from .streamlit_ui import render_hero, render_section_header

MODULE_ICONS = {
    "career": "💼",
    "data_science": "📊",
    "research": "🔬",
}


def render_platform_navigation() -> str:
    """Display the main platform navigation."""

    options = {
        "Home": "home",
        **{module.name: module.key for module in PLATFORM_MODULES},
    }

    selected = st.radio(
        "Choose a workspace",
        options=list(options),
        horizontal=True,
        key="platform_navigation",
    )

    return options[selected]


def select_workspace(workspace_name: str) -> None:
    """Navigate to the selected workspace."""

    st.session_state["platform_navigation"] = workspace_name


def render_platform_home() -> None:
    """Display the platform homepage."""

    render_hero(
        eyebrow="AI-powered professional and academic assistance",
        title="Advance your career.",
        highlighted_title="Accelerate your research.",
        description=(
            "Explore intelligent tools for career development, "
            "data science, and academic research."
        ),
        badges=(
            "Agentic AI",
            "Evidence-grounded assistance",
            "Human-centered workflows",
        ),
    )

    render_section_header(
        eyebrow="Explore the platform",
        title="Choose your workspace",
        description=(
            "Discover specialized AI tools designed to support "
            "your professional and academic goals."
        ),
    )

    columns = st.columns(len(PLATFORM_MODULES))

    for column, module in zip(columns, PLATFORM_MODULES):
        with column:
            with st.container(border=True):
                st.subheader(f"{MODULE_ICONS[module.key]} {module.name}")

                st.write(module.description)

                available = sum(tool.available for tool in module.tools)

                st.metric(
                    "Implemented tools",
                    f"{available}/{len(module.tools)}",
                )

                for tool in module.tools:
                    status = "Available" if tool.available else "Planned"
                    st.write(f"**{tool.name}** — {status}")

                st.button(
                    f"Open {module.name}",
                    key=f"open_{module.key}",
                    on_click=select_workspace,
                    args=(module.name,),
                    width="stretch",
                )


def render_career_navigation() -> str:
    """Display the career assistance tool selector."""

    career = next(module for module in PLATFORM_MODULES if module.key == "career")

    options = {tool.name: tool.key for tool in career.tools}

    selected = st.selectbox(
        "Choose a career assistance tool",
        options=list(options),
        key="career_tool_navigation",
    )

    return options[selected]


def render_module_preview(module_key: str) -> None:
    """Display the tools within a module under development."""

    module = next(item for item in PLATFORM_MODULES if item.key == module_key)

    render_section_header(
        eyebrow="Platform workspace",
        title=module.name,
        description=module.description,
    )

    for tool in module.tools:
        with st.container(border=True):
            st.subheader(tool.name)

            if tool.available:
                st.success("Available")
            else:
                st.info("Coming soon")
