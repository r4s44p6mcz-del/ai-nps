from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.ai import LlmTask, ModelRegistry
from nps_platform.models.core import AnswerChoice, QuestionEdge, QuestionNode, Response
from nps_platform.schemas.workbench import (
    DataObjectDetail,
    DataObjectField,
    DataObjectRowsPage,
    DataObjectSummary,
)
from nps_platform.services.raw_answers import RawAnswerService
from nps_platform.services.structure_gaps import StructureGapService


@dataclass(frozen=True)
class DataObjectDefinition:
    key: str
    title: str
    schema_group: str
    mission: str
    grain: str
    logic: str
    source_tables: list[str]
    fields: list[DataObjectField]
    warnings: list[str]
    sample_prompts: list[str]
    default_sort: list[str]


DATA_OBJECTS: dict[str, DataObjectDefinition] = {
    "quality_structure_gaps": DataObjectDefinition(
        key="quality_structure_gaps",
        title="问卷结构缺口",
        schema_group="quality",
        mission="暴露问卷逆向和数据处理中的未确认归属、无样本、低置信映射和模板化路径风险。",
        grain="一个月份下的一个结构质量问题",
        logic="由分析对象、问卷边和作答状态实时计算，优先服务 UI 诊断和人工治理。",
        source_tables=["core.question_node", "core.question_edge", "core.response"],
        fields=[
            DataObjectField(
                name="gap_type", type="text", description="结构缺口类型", source="service"
            ),
            DataObjectField(
                name="severity", type="text", description="处理优先级", source="service"
            ),
            DataObjectField(
                name="display_name",
                type="text",
                description="相关题目或全局对象",
                source="core.question_node",
            ),
            DataObjectField(name="summary", type="text", description="问题说明", source="service"),
            DataObjectField(
                name="suggested_action", type="text", description="可执行处理建议", source="service"
            ),
        ],
        warnings=["这是治理视角，不等同于业务问题严重度。"],
        sample_prompts=["找出当前月份问卷结构缺口", "哪些主观题还没有确认上级归属"],
        default_sort=["severity", "display_name"],
    ),
    "fact_answer_long": DataObjectDefinition(
        key="fact_answer_long",
        title="答案长表",
        schema_group="core",
        mission="把 Excel 宽表重组为可筛选、可验证的长表，用于核对指标、选项和主观原声。",
        grain="一个样本 × 一个题目 × 一类答案",
        logic=(
            "由 response、question_node、answer_score、answer_choice、answer_text "
            "和 node_state 汇总。"
        ),
        source_tables=[
            "core.response",
            "core.question_node",
            "core.answer_score",
            "core.answer_choice",
            "core.answer_text",
            "core.response_node_state",
        ],
        fields=[
            DataObjectField(
                name="response_id", type="uuid", description="样本回答 ID", source="core.response"
            ),
            DataObjectField(
                name="business_domain",
                type="text",
                description="业务域",
                source="core.question_node",
            ),
            DataObjectField(
                name="survey_path",
                type="json",
                description="问卷层级路径",
                source="core.question_node",
            ),
            DataObjectField(
                name="question_text",
                type="text",
                description="题目展示名",
                source="core.question_node",
            ),
            DataObjectField(
                name="answer_kind",
                type="text",
                description="score/choice/open_text/state",
                source="service",
            ),
            DataObjectField(
                name="answer_value",
                type="text/number",
                description="标准化答案值",
                source="core.answer_*",
            ),
            DataObjectField(
                name="text_value",
                type="text",
                description="主观反馈原文",
                source="core.answer_text",
            ),
        ],
        warnings=["分页单位是样本页，展开后行数可能大于 limit。", "下载的是当前页，不是全量导出。"],
        sample_prompts=["查询某板块下所有主观反馈题", "验证某个 NPS 化指标的样本来源"],
        default_sort=["response_id", "survey_path"],
    ),
    "catalog_question_nodes": DataObjectDefinition(
        key="catalog_question_nodes",
        title="题目目录",
        schema_group="catalog",
        mission="解释问卷被系统逆向后的题目、题型、层级、业务域和分析口径。",
        grain="一个问卷版本下的一个题目节点",
        logic="直接读取当前月份涉及的 survey_version 下 question_node。",
        source_tables=["core.question_node", "core.response"],
        fields=[
            DataObjectField(
                name="question_id",
                type="uuid",
                description="题目节点 ID",
                source="core.question_node",
            ),
            DataObjectField(
                name="display_name",
                type="text",
                description="题目标准展示名",
                source="core.question_node",
            ),
            DataObjectField(
                name="source_column",
                type="text",
                description="Excel 原始列名",
                source="core.question_node",
            ),
            DataObjectField(
                name="analysis_level",
                type="text",
                description="overall/board/sub_domain/question/text_question",
                source="core.question_node",
            ),
            DataObjectField(
                name="parent_question_id",
                type="uuid",
                description="默认父节点",
                source="core.question_node",
            ),
            DataObjectField(
                name="business_domain",
                type="text",
                description="业务域",
                source="core.question_node",
            ),
            DataObjectField(
                name="confidence",
                type="number",
                description="题型与归属推断置信度",
                source="core.question_node",
            ),
        ],
        warnings=["display_name 可能经过标准化，不等于 Excel 原始列名。"],
        sample_prompts=["解释当前问卷的层级结构", "找出所有 text_question"],
        default_sort=["ordinal"],
    ),
    "catalog_question_edges": DataObjectDefinition(
        key="catalog_question_edges",
        title="问卷路径与层级边",
        schema_group="catalog",
        mission="展示评分、选项、主观题之间的路径、条件跳转和推断层级关系。",
        grain="一个问卷版本下的一条题目边",
        logic="读取 question_edge 并关联 source/target question_node。",
        source_tables=["core.question_edge", "core.question_node"],
        fields=[
            DataObjectField(
                name="source_display_name",
                type="text",
                description="源题目",
                source="core.question_node",
            ),
            DataObjectField(
                name="target_display_name",
                type="text",
                description="目标题目",
                source="core.question_node",
            ),
            DataObjectField(
                name="edge_type",
                type="text",
                description="branch_condition 或 hierarchy_inferred",
                source="core.question_edge",
            ),
            DataObjectField(
                name="condition",
                type="json",
                description="触发条件或推断规则",
                source="core.question_edge",
            ),
            DataObjectField(
                name="confidence",
                type="number",
                description="边置信度",
                source="core.question_edge",
            ),
        ],
        warnings=["hierarchy_inferred 是系统推断关系，不一定是问卷真实跳转。"],
        sample_prompts=["解释问卷跳转路径", "找出所有系统推断的层级边"],
        default_sort=["source_display_name", "target_display_name"],
    ),
    "llm_task_trace": DataObjectDefinition(
        key="llm_task_trace",
        title="LLM 任务账本",
        schema_group="ai",
        mission="回溯主观题聚类等 LLM 节点使用的模型、提示词、输入范围和状态。",
        grain="一个 LLM 调用任务",
        logic="读取 ai.llm_task，并按 input_scope_json.period_key 过滤当前月份。",
        source_tables=["ai.llm_task", "ai.model_registry", "ai.prompt_template"],
        fields=[
            DataObjectField(
                name="task_id", type="uuid", description="LLM 任务 ID", source="ai.llm_task"
            ),
            DataObjectField(
                name="task_key", type="text", description="任务自然键", source="ai.llm_task"
            ),
            DataObjectField(
                name="status", type="text", description="任务状态", source="ai.llm_task"
            ),
            DataObjectField(
                name="model_provider",
                type="text",
                description="模型供应商",
                source="ai.model_registry",
            ),
            DataObjectField(
                name="model_name", type="text", description="模型名称", source="ai.model_registry"
            ),
            DataObjectField(
                name="input_scope", type="json", description="透明输入范围", source="ai.llm_task"
            ),
        ],
        warnings=["V0 展示任务级账本，raw output 详情仍通过 Harness trace 查看。"],
        sample_prompts=["查看当前月份 LLM 任务", "解释某次主观题分析的模型资源"],
        default_sort=["task_key"],
    ),
}


class DataObjectService:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.session_factory = make_session_factory(database_url)
        self.raw_answers = RawAnswerService(database_url)
        self.structure_gaps = StructureGapService(database_url)

    def list_objects(self, period_key: str) -> list[DataObjectSummary]:
        return [self._summary(definition) for definition in DATA_OBJECTS.values()]

    def get_object(self, period_key: str, object_key: str) -> DataObjectDetail:
        definition = self._definition(object_key)
        return DataObjectDetail(
            **self._summary(definition).model_dump(),
            logic=definition.logic,
            source_tables=definition.source_tables,
            fields=definition.fields,
            warnings=definition.warnings,
            sample_prompts=definition.sample_prompts,
        )

    def list_rows(
        self,
        period_key: str,
        object_key: str,
        limit: int = 100,
        offset: int = 0,
    ) -> DataObjectRowsPage:
        limit = max(1, min(limit, 500))
        offset = max(0, offset)
        self._definition(object_key)
        if object_key == "fact_answer_long":
            page = self.raw_answers.list_answers(period_key, limit=limit, offset=offset)
            return DataObjectRowsPage(
                period_key=period_key,
                object_key=object_key,
                total=self._fact_answer_long_total(period_key),
                limit=page.limit,
                offset=page.offset,
                rows=[row.model_dump() for row in page.rows],
            )
        if object_key == "quality_structure_gaps":
            rows = [gap.model_dump() for gap in self.structure_gaps.list_gaps(period_key)]
            return self._page(period_key, object_key, rows, limit, offset)
        if object_key == "catalog_question_nodes":
            return self._question_nodes(period_key, object_key, limit, offset)
        if object_key == "catalog_question_edges":
            return self._question_edges(period_key, object_key, limit, offset)
        if object_key == "llm_task_trace":
            return self._llm_tasks(period_key, object_key, limit, offset)
        raise ValueError(f"Unknown data object: {object_key}")

    def _question_nodes(
        self,
        period_key: str,
        object_key: str,
        limit: int,
        offset: int,
    ) -> DataObjectRowsPage:
        with self.session_factory() as session:
            survey_version_ids = self._survey_version_ids(session, period_key)
            total = (
                session.scalar(
                    select(func.count(QuestionNode.id)).where(
                        QuestionNode.survey_version_id.in_(survey_version_ids)
                    )
                )
                or 0
            )
            nodes = list(
                session.scalars(
                    select(QuestionNode)
                    .where(QuestionNode.survey_version_id.in_(survey_version_ids))
                    .order_by(QuestionNode.survey_version_id, QuestionNode.ordinal)
                    .limit(limit)
                    .offset(offset)
                )
            )
        rows = [
            {
                "question_id": node.id,
                "display_name": node.display_name,
                "source_column": node.source_column,
                "module": node.module,
                "question_type": node.question_type,
                "analysis_level": node.analysis_level,
                "parent_question_id": node.parent_question_id,
                "business_domain": node.business_domain,
                "comparable_group": node.comparable_group,
                "survey_path": node.survey_path_json or [],
                "ordinal": node.ordinal,
                "confidence": node.confidence,
            }
            for node in nodes
        ]
        return DataObjectRowsPage(
            period_key=period_key,
            object_key=object_key,
            total=total,
            limit=limit,
            offset=offset,
            rows=rows,
        )

    def _question_edges(
        self,
        period_key: str,
        object_key: str,
        limit: int,
        offset: int,
    ) -> DataObjectRowsPage:
        source = aliased(QuestionNode)
        target = aliased(QuestionNode)
        with self.session_factory() as session:
            survey_version_ids = self._survey_version_ids(session, period_key)
            total = (
                session.scalar(
                    select(func.count(QuestionEdge.id)).where(
                        QuestionEdge.survey_version_id.in_(survey_version_ids)
                    )
                )
                or 0
            )
            rows = session.execute(
                select(QuestionEdge, source.display_name, target.display_name)
                .join(source, QuestionEdge.source_question_id == source.id)
                .join(target, QuestionEdge.target_question_id == target.id)
                .where(QuestionEdge.survey_version_id.in_(survey_version_ids))
                .order_by(source.ordinal, target.ordinal)
                .limit(limit)
                .offset(offset)
            ).all()
        data = [
            {
                "edge_id": edge.id,
                "source_question_id": edge.source_question_id,
                "source_display_name": source_name,
                "target_question_id": edge.target_question_id,
                "target_display_name": target_name,
                "edge_type": edge.edge_type,
                "condition": edge.condition_json,
                "confidence": edge.confidence,
            }
            for edge, source_name, target_name in rows
        ]
        return DataObjectRowsPage(
            period_key=period_key,
            object_key=object_key,
            total=total,
            limit=limit,
            offset=offset,
            rows=data,
        )

    def _llm_tasks(
        self,
        period_key: str,
        object_key: str,
        limit: int,
        offset: int,
    ) -> DataObjectRowsPage:
        with self.session_factory() as session:
            period_expr = LlmTask.input_scope_json.op("->>")("period_key")
            statement = (
                select(LlmTask, ModelRegistry.provider, ModelRegistry.model_name)
                .outerjoin(ModelRegistry, LlmTask.model_id == ModelRegistry.id)
                .where(period_expr == period_key)
            )
            total = (
                session.scalar(select(func.count(LlmTask.id)).where(period_expr == period_key)) or 0
            )
            rows = session.execute(
                statement.order_by(LlmTask.task_key).limit(limit).offset(offset)
            ).all()
        data = [
            {
                "task_id": task.id,
                "task_key": task.task_key,
                "status": task.status,
                "model_provider": provider,
                "model_name": model_name,
                "max_concurrency": task.max_concurrency,
                "batch_size": task.batch_size,
                "input_scope": task.input_scope_json,
            }
            for task, provider, model_name in rows
        ]
        return DataObjectRowsPage(
            period_key=period_key,
            object_key=object_key,
            total=total,
            limit=limit,
            offset=offset,
            rows=data,
        )

    def _fact_answer_long_total(self, period_key: str) -> int:
        with self.session_factory() as session:
            survey_version_ids = self._survey_version_ids(session, period_key)
            if not survey_version_ids:
                return 0

            month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
            response_counts = dict(
                session.execute(
                    select(Response.survey_version_id, func.count(Response.id))
                    .where(
                        month_expr == period_key,
                        Response.survey_version_id.in_(survey_version_ids),
                    )
                    .group_by(Response.survey_version_id)
                ).all()
            )
            node_counts = dict(
                session.execute(
                    select(QuestionNode.survey_version_id, func.count(QuestionNode.id))
                    .where(QuestionNode.survey_version_id.in_(survey_version_ids))
                    .group_by(QuestionNode.survey_version_id)
                ).all()
            )
            base_rows = sum(
                response_counts.get(survey_version_id, 0) * node_counts.get(survey_version_id, 0)
                for survey_version_id in survey_version_ids
            )
            choice_rows = session.execute(
                select(
                    AnswerChoice.response_id,
                    AnswerChoice.question_node_id,
                    func.count(AnswerChoice.id),
                )
                .join(Response, AnswerChoice.response_id == Response.id)
                .join(QuestionNode, AnswerChoice.question_node_id == QuestionNode.id)
                .where(
                    month_expr == period_key,
                    Response.survey_version_id == QuestionNode.survey_version_id,
                    Response.survey_version_id.in_(survey_version_ids),
                )
                .group_by(AnswerChoice.response_id, AnswerChoice.question_node_id)
            ).all()
        return base_rows + sum(max(choice_count - 1, 0) for *_ids, choice_count in choice_rows)

    def _survey_version_ids(self, session, period_key: str) -> list[str]:
        month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
        return list(
            session.scalars(
                select(Response.survey_version_id)
                .where(month_expr == period_key)
                .distinct()
                .order_by(Response.survey_version_id)
            )
        )

    def _definition(self, object_key: str) -> DataObjectDefinition:
        try:
            return DATA_OBJECTS[object_key]
        except KeyError as exc:
            raise ValueError(f"Unknown data object: {object_key}") from exc

    @staticmethod
    def _summary(definition: DataObjectDefinition) -> DataObjectSummary:
        return DataObjectSummary(
            key=definition.key,
            title=definition.title,
            schema_group=definition.schema_group,
            mission=definition.mission,
            grain=definition.grain,
            default_sort=definition.default_sort,
        )

    @staticmethod
    def _page(
        period_key: str,
        object_key: str,
        rows: list[dict[str, Any]],
        limit: int,
        offset: int,
    ) -> DataObjectRowsPage:
        return DataObjectRowsPage(
            period_key=period_key,
            object_key=object_key,
            total=len(rows),
            limit=limit,
            offset=offset,
            rows=rows[offset : offset + limit],
        )
