from __future__ import annotations

from typing import Any


def build_issue_card(title: str, module: str, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    impact_scope = "以当前分析月份和触达该题目的样本为准"
    actions = [
        "按车型和用车场景复核问题集中度",
        "抽取高严重度原声复盘具体触点",
        "建立下月同口径指标观察变化",
    ]
    validation_metrics = ["低分率0-8", "主题占比", "总体推荐均值", "产品体验均值"]
    uncertainty = "MVP阶段以统计和语义证据联合判断，因果结论需在样本和混杂变量充分后确认"

    return {
        "title": title,
        "所属模块": module,
        "问题定义": f"{module}中出现「{title}」相关负向体验信号。",
        "影响人群": "选择相关改进方向且评分为0-8分的用户",
        "影响范围": impact_scope,
        "证据链": evidence,
        "可能机制": "评分低、选项集中和主观反馈主题共同指向具体体验短板。",
        "建议动作": actions,
        "验证指标": validation_metrics,
        "风险/置信度": uncertainty,
        "样例原声": [],
        "适用专业域": ["产品体验", "补能体验", "用户研究"],
        "actionability": {
            "specific_object": title,
            "scenario": impact_scope,
            "actions": actions,
            "validation_metrics": validation_metrics,
            "uncertainty": uncertainty,
        },
    }
