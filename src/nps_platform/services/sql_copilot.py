from __future__ import annotations

import re

from nps_platform.schemas.workbench import SqlCopilotResponse, SqlSafetyCheck
from nps_platform.services.data_objects import DataObjectService

MUTATION_KEYWORDS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "TRUNCATE",
    "DROP",
    "ALTER",
    "CREATE",
    "COPY",
    "CALL",
    "DO",
)

ALLOWED_STARTERS = ("SELECT", "WITH", "EXPLAIN")
MAX_LIMIT = 5000
DEFAULT_LIMIT = 200


def validate_readonly_sql(sql: str) -> SqlSafetyCheck:
    normalized = sql.strip().rstrip(";").strip()
    reasons: list[str] = []
    upper = normalized.upper()

    if not normalized:
        return SqlSafetyCheck(allowed=False, reasons=["SQL 为空"], normalized_sql="")

    for keyword in MUTATION_KEYWORDS:
        if re.search(rf"\b{keyword}\b", upper):
            reasons.append(f"禁止使用 {keyword}")

    if not upper.startswith(ALLOWED_STARTERS):
        reasons.append("只允许 SELECT、WITH 或 EXPLAIN 开头的只读查询")

    if reasons:
        return SqlSafetyCheck(allowed=False, reasons=reasons, normalized_sql=normalized)

    normalized = _normalize_limit(normalized)
    return SqlSafetyCheck(allowed=True, reasons=["只读 SQL 校验通过"], normalized_sql=normalized)


def _normalize_limit(sql: str) -> str:
    limit_match = re.search(r"\blimit\s+(\d+)\b", sql, flags=re.IGNORECASE)
    if limit_match is None:
        return f"{sql} limit {DEFAULT_LIMIT}"
    requested = int(limit_match.group(1))
    if requested <= MAX_LIMIT:
        return sql
    return re.sub(
        r"\blimit\s+\d+\b",
        f"limit {MAX_LIMIT}",
        sql,
        count=1,
        flags=re.IGNORECASE,
    )


class SqlCopilotService:
    def __init__(self, database_url: str):
        self.data_objects = DataObjectService(database_url)

    def preview(
        self,
        *,
        period_key: str,
        object_key: str,
        user_prompt: str,
        scenario_key: str | None = None,
    ) -> SqlCopilotResponse:
        self.data_objects.get_object(period_key, object_key)
        generated_sql = self._template_sql(period_key, object_key, user_prompt, scenario_key)
        safety = validate_readonly_sql(generated_sql)
        return SqlCopilotResponse(
            period_key=period_key,
            object_key=object_key,
            scenario_key=scenario_key,
            generated_sql=generated_sql,
            explanation=self._explanation(object_key, user_prompt),
            used_objects=[object_key],
            filters=[f"period_key = '{period_key}'"],
            warnings=self._warnings(user_prompt),
            safety=safety,
        )

    def _template_sql(
        self,
        period_key: str,
        object_key: str,
        user_prompt: str,
        scenario_key: str | None,
    ) -> str:
        prompt = user_prompt or ""
        if object_key == "quality_structure_gaps":
            return (
                "select gap_type, severity, display_name, summary, suggested_action "
                "from quality_structure_gaps "
                f"where period_key = '{period_key}' "
                "order by severity desc, display_name limit 200"
            )
        if object_key == "catalog_question_nodes":
            if "主观" in prompt or "text" in prompt.lower():
                return (
                    "select display_name, analysis_level, business_domain, parent_question_id, "
                    "confidence from catalog_question_nodes "
                    f"where period_key = '{period_key}' and analysis_level = 'text_question' "
                    "order by business_domain, display_name limit 200"
                )
            return (
                "select display_name, analysis_level, business_domain, parent_question_id, "
                "confidence from catalog_question_nodes "
                f"where period_key = '{period_key}' order by ordinal limit 200"
            )
        if object_key == "catalog_question_edges":
            return (
                "select source_display_name, target_display_name, edge_type, condition, confidence "
                "from catalog_question_edges "
                f"where period_key = '{period_key}' limit 200"
            )
        if object_key == "llm_task_trace":
            return (
                "select task_id, task_key, status, model_provider, model_name, input_scope "
                "from llm_task_trace "
                f"where period_key = '{period_key}' order by task_key limit 200"
            )
        if object_key == "fact_answer_long":
            if "销售" in prompt:
                return (
                    "select source_id, business_domain, survey_path, question_text, answer_kind, "
                    "answer_value, text_value, node_state from fact_answer_long "
                    f"where period_key = '{period_key}' and business_domain = '销售服务' "
                    "and answer_kind = 'open_text' limit 200"
                )
            return (
                "select source_id, business_domain, survey_path, question_text, answer_kind, "
                "answer_value, text_value, node_state from fact_answer_long "
                f"where period_key = '{period_key}' limit 200"
            )
        raise ValueError(f"Unknown data object: {object_key}")

    @staticmethod
    def _explanation(object_key: str, user_prompt: str) -> str:
        return (
            f"基于当前数据对象 {object_key} 和用户问题生成只读 SQL 预览。"
            "V0 只生成查询建议与安全校验结果，不执行任意自由 SQL。"
        )

    @staticmethod
    def _warnings(user_prompt: str) -> list[str]:
        warnings: list[str] = []
        if any(keyword in user_prompt.upper() for keyword in MUTATION_KEYWORDS):
            warnings.append("用户问题包含写入或结构变更意图，已按只读查询处理。")
        warnings.append("SQL 仅面向 curated 数据对象，底层物理表不直接暴露给 Copilot。")
        return warnings
