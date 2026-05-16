from nps_platform.inference.analysis_hierarchy import infer_analysis_metadata
from nps_platform.inference.question_rules import infer_question_profile


def test_overall_score_is_root_analysis_object():
    profile = infer_question_profile(
        "综合您的整体体验，您有多大可能推荐阿维塔？",
        [10, 9, 8, 6],
    )

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "overall"
    assert metadata.parent_display_name is None
    assert metadata.comparable_group == "overall"
    assert metadata.survey_path == ["总体体验评分"]


def test_product_score_is_same_level_board_object():
    profile = infer_question_profile("产品体验", [10, 9, 8, 7])

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "board"
    assert metadata.parent_display_name == "总体体验评分"
    assert metadata.comparable_group == "board_nps_like"
    assert metadata.business_domain == "产品体验"


def test_endurance_score_is_child_domain_object():
    profile = infer_question_profile("续航补能是否满意", [10, 8, 6])

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "sub_domain"
    assert metadata.parent_display_name == "产品体验评分"
    assert metadata.comparable_group == "product_sub_domain_nps_like"
    assert metadata.survey_path == ["总体体验评分", "产品体验评分", "续航补能评分"]
