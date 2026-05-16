from __future__ import annotations

from dataclasses import dataclass

from nps_platform.inference.question_rules import QuestionProfile


@dataclass(frozen=True)
class AnalysisMetadata:
    analysis_level: str
    parent_display_name: str | None
    comparable_group: str
    business_domain: str
    survey_path: list[str]


BOARD_SCORE_NAMES = {
    "产品体验评分": "产品体验",
    "销售服务": "销售服务",
    "交付服务": "交付服务",
    "售后服务": "售后服务",
    "品牌形象": "品牌形象",
}

PRODUCT_SUB_DOMAIN_NAMES = {
    "续航补能评分",
    "智能空间评分",
    "辅助驾驶评分",
    "驾驶体验评分",
    "空间舒适评分",
    "健康安全评分",
    "内外饰评分",
    "造型设计评分",
}


def infer_analysis_metadata(profile: QuestionProfile) -> AnalysisMetadata:
    name = profile.display_name
    if name == "总体体验评分":
        return AnalysisMetadata(
            analysis_level="overall",
            parent_display_name=None,
            comparable_group="overall",
            business_domain="总体",
            survey_path=[name],
        )
    if name in BOARD_SCORE_NAMES:
        return AnalysisMetadata(
            analysis_level="board",
            parent_display_name="总体体验评分",
            comparable_group="board_nps_like",
            business_domain=BOARD_SCORE_NAMES[name],
            survey_path=["总体体验评分", name],
        )
    if name in PRODUCT_SUB_DOMAIN_NAMES or (profile.module == "产品体验" and profile.is_score):
        return AnalysisMetadata(
            analysis_level="sub_domain",
            parent_display_name="产品体验评分",
            comparable_group="product_sub_domain_nps_like",
            business_domain="产品体验",
            survey_path=["总体体验评分", "产品体验评分", name],
        )
    if profile.is_open_text:
        return AnalysisMetadata(
            analysis_level="text_question",
            parent_display_name=None,
            comparable_group=f"{profile.module}:text",
            business_domain=profile.module,
            survey_path=[profile.module, name],
        )
    return AnalysisMetadata(
        analysis_level="question",
        parent_display_name=None,
        comparable_group=f"{profile.module}:question",
        business_domain=profile.module,
        survey_path=[profile.module, name],
    )
