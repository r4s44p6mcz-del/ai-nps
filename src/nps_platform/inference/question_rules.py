from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class QuestionProfile:
    source_column: str
    display_name: str
    module: str
    question_type: str
    is_score: bool
    is_open_text: bool
    confidence: float
    evidence: dict[str, Any]
    analysis_level: str = "question"
    parent_display_name: str | None = None
    comparable_group: str | None = None
    business_domain: str | None = None
    survey_path: list[str] | None = None


MODULE_KEYWORDS: dict[str, list[str]] = {
    "总体": ["整体体验", "推荐阿维塔", "推荐原因", "总体", "给出该分数的原因"],
    "产品体验": [
        "产品体验",
        "能耗",
        "续航补能",
        "智能空间",
        "座舱",
        "车机",
        "辅助驾驶",
        "智驾",
        "驾驶体验",
        "空间舒适",
        "健康安全",
        "内外饰",
        "造型设计",
        "造型",
    ],
    "销售服务": ["销售", "购车"],
    "交付服务": ["交付", "交车"],
    "售后服务": ["售后", "维保"],
    "品牌形象": ["品牌"],
}

SCORE_COLUMN_NAMES = {
    "销售服务",
    "交付服务",
    "售后服务",
    "售后服务_1",
    "品牌形象",
    "产品体验",
}


def _module_for(column_name: str) -> tuple[str, list[str]]:
    for module, keywords in MODULE_KEYWORDS.items():
        matched_keywords = [keyword for keyword in keywords if keyword in column_name]
        if matched_keywords:
            return module, matched_keywords
    return "其他", []


def _is_score_values(values: list[Any]) -> bool:
    cleaned = [value for value in values if value is not None and str(value).strip() != ""]
    if not cleaned:
        return False

    numeric_values: list[float] = []
    for value in cleaned:
        try:
            numeric_values.append(float(value))
        except (TypeError, ValueError):
            return False

    return all(0 <= value <= 10 and value == int(value) for value in numeric_values)


def _is_explicit_score_column(column_name: str) -> bool:
    return "是否满意" in column_name or column_name in SCORE_COLUMN_NAMES


def _is_open_text_column(column_name: str) -> bool:
    return (
        "开放题" in column_name
        or "哪些方面让您不满意" in column_name
        or "主观反馈" in column_name
        or "请填写您给出该分数的原因" in column_name
        or "还有哪些" in column_name
        or "哪些感受或建议" in column_name
        or "哪些不满意或建议" in column_name
        or "还有什么" in column_name
        or "其他建议" in column_name
    )


def _display_name(column_name: str) -> str:
    if "有多大可能推荐阿维塔" in column_name:
        return "总体体验评分"
    if "产品体验" in column_name and "提升后会增加您的推荐意愿" in column_name:
        return "产品体验改进方向"
    if "阿维塔" in column_name and "提升后会增加您的推荐意愿" in column_name:
        return "总体改进方向"
    if "提升后增加推荐意愿" in column_name:
        return "总体改进方向"
    if column_name == "产品体验":
        return "产品体验评分"
    if column_name in {"销售服务", "交付服务", "售后服务", "售后服务_1", "品牌形象"}:
        return column_name.replace("_1", "")
    if "选择【产品体验】的原因" in column_name:
        return "产品体验改进方向"
    if "续航补能" in column_name and "是否满意" in column_name:
        return "续航补能评分"
    if "续航补能" in column_name and "做出上述判断" in column_name:
        return "续航补能判断依据"
    if "续航补能" in column_name and "不满意" in column_name:
        return "续航补能不满意原因"
    if "辅助驾驶" in column_name and "是否满意" in column_name:
        return "辅助驾驶评分"
    if "空间舒适" in column_name and "是否满意" in column_name:
        return "空间舒适评分"
    if "驾驶体验" in column_name and "是否满意" in column_name:
        return "驾驶体验评分"
    if "智能空间" in column_name and "是否满意" in column_name:
        return "智能空间评分"
    if "健康安全" in column_name and "是否满意" in column_name:
        return "健康安全评分"
    if "内外饰" in column_name and "是否满意" in column_name:
        return "内外饰评分"
    if "造型" in column_name and "是否满意" in column_name:
        return "造型设计评分"
    if "购车" in column_name and _is_open_text_column(column_name):
        return "购车环节主观反馈"
    if "交付" in column_name and _is_open_text_column(column_name):
        return "交付环节主观反馈"
    if "维保" in column_name and _is_open_text_column(column_name):
        return "维保服务主观反馈"
    if "售后" in column_name and _is_open_text_column(column_name):
        return "售后服务主观反馈"
    if "品牌" in column_name and _is_open_text_column(column_name):
        return "品牌形象主观反馈"
    if "辅助驾驶" in column_name and _is_open_text_column(column_name):
        return "辅助驾驶主观反馈"
    if "空间舒适" in column_name and _is_open_text_column(column_name):
        return "空间舒适主观反馈"
    if "驾驶体验" in column_name and _is_open_text_column(column_name):
        return "驾驶体验主观反馈"
    if "智能空间" in column_name and _is_open_text_column(column_name):
        return "智能空间主观反馈"
    if "健康安全" in column_name and _is_open_text_column(column_name):
        return "健康安全主观反馈"
    if "内外饰" in column_name and _is_open_text_column(column_name):
        return "内外饰主观反馈"
    if "造型" in column_name and _is_open_text_column(column_name):
        return "造型设计主观反馈"
    if "请填写您给出该分数的原因" in column_name:
        return "总体推荐原因"
    return column_name


def _json_friendly_sample_values(sample_values: list[Any]) -> list[str | None]:
    return [None if value is None else str(value) for value in sample_values[:5]]


def infer_question_profile(column_name: str, sample_values: list[Any]) -> QuestionProfile:
    is_open_text = _is_open_text_column(column_name)
    is_explicit_score = _is_explicit_score_column(column_name)
    is_score = is_explicit_score or (not is_open_text and _is_score_values(sample_values))

    if is_score:
        question_type = "score"
    elif is_open_text:
        question_type = "open_text"
    elif (
        "原因" in column_name
        or "方面" in column_name
        or "选择" in column_name
        or "哪些内容" in column_name
    ):
        question_type = "choice"
    else:
        question_type = "attribute"

    module, matched_keywords = _module_for(column_name)
    return QuestionProfile(
        source_column=column_name,
        display_name=_display_name(column_name),
        module=module,
        question_type=question_type,
        is_score=is_score,
        is_open_text=is_open_text,
        confidence=0.85,
        evidence={
            "rule": "keyword_and_value_distribution",
            "matched_keywords": matched_keywords,
            "sample_values": _json_friendly_sample_values(sample_values),
        },
    )
