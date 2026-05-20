from nps_platform.llm.prompt_repository import FilePromptCatalog


def test_prompt_catalog_loads_subjective_semantic_prompt_from_config_file():
    prompt = FilePromptCatalog().get("subjective_semantic", "v1")

    assert prompt.prompt_key == "subjective_semantic"
    assert prompt.version == "v1"
    assert "仅输出 JSON" in prompt.template_text
    assert "taxonomy_status enum: existing, new, merge_candidate, review_required" in prompt.template_text
    assert prompt.output_schema_json["top_level"] == "items"


def test_prompt_catalog_loads_nps_insight_prompt_without_code_embedded_text():
    prompt = FilePromptCatalog().get("nps_insight", "v1")

    assert prompt.prompt_key == "nps_insight"
    assert prompt.version == "v1"
    assert "只分析一个业务 Group 的 NPS 走势" in prompt.template_text
    assert "child_group_changes" in prompt.template_text
    assert prompt.output_schema_json["top_level"] == "nps_insight"
