from job_match_agent.platform_catalog import PLATFORM_MODULES


def test_platform_modules():
    assert len(PLATFORM_MODULES) == 3

    assert {module.key for module in PLATFORM_MODULES} == {
        "career",
        "data_science",
        "research",
    }


def test_unique_tool_keys():
    keys = [tool.key for module in PLATFORM_MODULES for tool in module.tools]

    assert len(keys) == len(set(keys))


def test_available_tools():
    available_tools = [
        tool.key
        for module in PLATFORM_MODULES
        for tool in module.tools
        if tool.available
    ]

    assert available_tools == [
        "job_match",
        "resume",
        "cover_letter",
        "interview",
        "skill_gap",
    ]
