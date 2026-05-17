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

SERVICE_DOMAIN_RULES = [
    ("销售服务", ("销售", "购车", "门店", "顾问", "试驾")),
    ("交付服务", ("交付", "提车", "交车")),
    ("售后服务", ("售后", "维保", "维修", "保养", "服务中心")),
    ("品牌形象", ("品牌", "形象", "传播", "认知")),
]

PRODUCT_SUB_DOMAIN_RULES = {
    "续航补能评分": ("续航", "补能", "充电", "能耗"),
    "智能空间评分": ("智能空间", "座舱", "车机", "语音", "屏幕"),
    "辅助驾驶评分": ("辅助驾驶", "智驾", "泊车", "领航"),
    "驾驶体验评分": ("驾驶体验", "操控", "动力", "制动"),
    "空间舒适评分": ("空间舒适", "空间", "座椅", "舒适"),
    "健康安全评分": ("健康安全", "安全", "异味", "健康"),
    "内外饰评分": ("内外饰", "内饰", "外饰", "材质"),
    "造型设计评分": ("造型", "外观", "设计"),
}


def _service_domain_for(name: str, module: str) -> str | None:
    text = f"{module} {name}"
    for domain, keywords in SERVICE_DOMAIN_RULES:
        if any(keyword in text for keyword in keywords):
            return domain
    return None


def _product_sub_domain_for(name: str) -> str | None:
    for score_name, keywords in PRODUCT_SUB_DOMAIN_RULES.items():
        if any(keyword in name for keyword in keywords):
            return score_name
    return None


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
        product_parent = _product_sub_domain_for(name)
        if profile.module == "产品体验" and product_parent:
            return AnalysisMetadata(
                analysis_level="text_question",
                parent_display_name=product_parent,
                comparable_group="产品体验:text",
                business_domain="产品体验",
                survey_path=["总体体验评分", "产品体验评分", product_parent, name],
            )
        service_domain = _service_domain_for(name, profile.module)
        if service_domain:
            return AnalysisMetadata(
                analysis_level="text_question",
                parent_display_name=service_domain,
                comparable_group=f"{service_domain}:text",
                business_domain=service_domain,
                survey_path=["总体体验评分", service_domain, name],
            )
        if name == "总体推荐原因" or profile.module == "总体":
            return AnalysisMetadata(
                analysis_level="text_question",
                parent_display_name="总体体验评分",
                comparable_group="总体:text",
                business_domain="总体",
                survey_path=["总体体验评分", name],
            )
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
