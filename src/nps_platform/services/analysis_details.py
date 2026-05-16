from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from sqlalchemy import func, select

from nps_platform.analysis.driver_suite import run_driver_suite
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.llm.subjective_pipeline import build_subjective_unit
from nps_platform.models.ai import LlmRawOutput, LlmTask, SemanticExtraction
from nps_platform.models.core import AnswerScore, AnswerText, QuestionEdge, QuestionNode, Response
from nps_platform.schemas.workbench import (
    AnalysisObjectDetailResponse,
    AnalysisObjectSummary,
    DriverResultSummary,
    EvidenceSetResponse,
    HarnessLink,
    SemanticSummary,
)
from nps_platform.services.analysis_objects import AnalysisObjectService
from nps_platform.services.bundles import text_summary
from nps_platform.services.workbench import WorkbenchService


class AnalysisDetailService:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.session_factory = make_session_factory(database_url)
        self.object_service = AnalysisObjectService(database_url)
        self.workbench_service = WorkbenchService(database_url)

    def get_detail(self, period_key: str, object_id: str) -> AnalysisObjectDetailResponse:
        selected_object = self._selected_object(period_key, object_id)
        with self.session_factory() as session:
            node = session.get(QuestionNode, selected_object.question_id)
            if node is None:
                raise ValueError(f"Unknown analysis object: {object_id}")

            scope_id = self._scope_id(node.survey_version_id, period_key)
            answer_bundle = self.workbench_service.get_answer_bundle(
                scope_id,
                selected_object.question_id,
            )
            driver_result = self._driver_summary(session, period_key, node)
            semantic_summary = self._semantic_summary(
                session=session,
                period_key=period_key,
                node=node,
                selected_object=selected_object,
            )
            evidence_set = self._evidence_set(
                scope_id=scope_id,
                object_summary=selected_object,
                driver_result=driver_result,
                semantic_summary=semantic_summary,
                base_evidence=self.workbench_service.get_evidence_set(scope_id),
                score_summary=answer_bundle.score_summary,
            )

        return AnalysisObjectDetailResponse(
            period_key=period_key,
            object=selected_object,
            answer_bundle=answer_bundle,
            driver_result=driver_result,
            semantic_summary=semantic_summary,
            evidence_set=evidence_set,
            harness=self._harness_link(
                period_key=period_key,
                object_summary=selected_object,
                driver_result=driver_result,
                semantic_summary=semantic_summary,
            ),
        )

    def _selected_object(self, period_key: str, object_id: str) -> AnalysisObjectSummary:
        objects = self.object_service.list_objects(period_key)
        for item in objects:
            if item.object_id == object_id:
                return item
        raise ValueError(f"Unknown analysis object {object_id} in period {period_key}")

    def _driver_summary(
        self,
        session,
        period_key: str,
        node: QuestionNode,
    ) -> DriverResultSummary:
        response_ids = self._response_ids(session, node.survey_version_id, period_key)
        if len(response_ids) < 3:
            return DriverResultSummary(
                available=False,
                reason="当前月份样本不足，无法运行驱动诊断。",
            )

        response_id_select = self._response_id_select(node.survey_version_id, period_key)
        target_node = self._driver_target_node(session, node, response_id_select)
        if target_node is None:
            return DriverResultSummary(
                available=False,
                reason="未找到可作为目标变量的上级或总体评分题。",
            )

        feature_nodes = self._driver_feature_nodes(session, node, target_node, response_id_select)
        if not feature_nodes:
            return DriverResultSummary(
                available=False,
                reason="未找到可与目标评分对齐的同级或下级评分题。",
                target_question_id=target_node.id,
                target_display_name=target_node.display_name,
            )

        target = self._score_series(session, target_node.id, response_ids)
        features = {
            feature_node.display_name: self._score_series(session, feature_node.id, response_ids)
            for feature_node in feature_nodes
        }
        result = run_driver_suite(target=target, features=features)
        usable_n = int(result.get("n") or 0)
        if usable_n < 3:
            return DriverResultSummary(
                available=False,
                reason="目标评分与特征评分交集样本不足，暂不展示驱动模型结果。",
                target_question_id=target_node.id,
                target_display_name=target_node.display_name,
                feature_count=len(feature_nodes),
                result=result,
            )

        return DriverResultSummary(
            available=True,
            target_question_id=target_node.id,
            target_display_name=target_node.display_name,
            feature_count=len(feature_nodes),
            result=result,
        )

    def _driver_target_node(self, session, node: QuestionNode, response_id_select) -> QuestionNode | None:
        if node.parent_question_id:
            parent = session.get(QuestionNode, node.parent_question_id)
            if parent is not None and self._score_count(session, parent.id, response_id_select) > 0:
                return parent

        overall = session.scalars(
            select(QuestionNode)
            .where(QuestionNode.survey_version_id == node.survey_version_id)
            .where(QuestionNode.analysis_level == "overall")
            .order_by(QuestionNode.ordinal)
        ).first()
        if overall is not None and self._score_count(session, overall.id, response_id_select) > 0:
            return overall

        if self._score_count(session, node.id, response_id_select) > 0:
            return node
        return None

    def _driver_feature_nodes(
        self,
        session,
        node: QuestionNode,
        target_node: QuestionNode,
        response_id_select,
    ) -> list[QuestionNode]:
        if node.parent_question_id:
            statement = (
                select(QuestionNode)
                .where(QuestionNode.survey_version_id == node.survey_version_id)
                .where(QuestionNode.parent_question_id == node.parent_question_id)
                .order_by(QuestionNode.ordinal)
            )
        else:
            statement = (
                select(QuestionNode)
                .where(QuestionNode.survey_version_id == node.survey_version_id)
                .where(QuestionNode.parent_question_id == node.id)
                .order_by(QuestionNode.ordinal)
            )

        feature_nodes = [
            candidate
            for candidate in session.scalars(statement).all()
            if candidate.id != target_node.id
            and self._score_count(session, candidate.id, response_id_select) > 0
        ]
        if not feature_nodes and node.id != target_node.id and self._score_count(
            session,
            node.id,
            response_id_select,
        ) > 0:
            feature_nodes = [node]
        return feature_nodes

    def _semantic_summary(
        self,
        *,
        session,
        period_key: str,
        node: QuestionNode,
        selected_object: AnalysisObjectSummary,
    ) -> SemanticSummary:
        response_id_select = self._response_id_select(node.survey_version_id, period_key)
        semantic_node = self._semantic_node(session, node, response_id_select)
        if semantic_node is None:
            return SemanticSummary(
                available=False,
                reason="当前对象及其直接下级暂未发现可分析的主观文本题。",
                themes=[],
            )

        texts = text_summary(
            session,
            semantic_node.id,
            sample_size=80,
            response_id_select=response_id_select,
        )
        unit = build_subjective_unit(
            period_key=period_key,
            question_id=semantic_node.id,
            question_name=semantic_node.display_name,
            upstream_context={
                "analysis_object_id": selected_object.object_id,
                "analysis_object_name": selected_object.display_name,
                "analysis_level": selected_object.analysis_level,
                "business_domain": selected_object.business_domain,
                "survey_path": selected_object.survey_path,
            },
            texts=texts.samples,
            max_samples=80,
        )
        task = self._matching_llm_task(
            session,
            period_key,
            question_id=semantic_node.id,
            question_name=semantic_node.display_name,
        )
        if task is None:
            return SemanticSummary(
                available=False,
                reason="已形成单月单主观题调用单元，但尚未发现可复用的 LLM 聚类任务。",
                unit=unit,
                item_count=texts.count,
                text_count=texts.count,
                themes=[],
            )

        raw_output = self._latest_raw_output(session, task.id)
        themes, parsed_item_count = self._theme_summary(session, raw_output)
        task_scope = task.input_scope_json or {}
        return SemanticSummary(
            available=raw_output is not None,
            reason=None if raw_output is not None else "已找到 LLM 任务，但尚未找到原始输出。",
            unit=unit,
            llm_task_id=task.id,
            item_count=texts.count,
            text_count=texts.count,
            parsed_item_count=parsed_item_count,
            matched_task_period_key=task_scope.get("period_key"),
            themes=themes,
        )

    def _semantic_node(self, session, node: QuestionNode, response_id_select) -> QuestionNode | None:
        if self._text_count(session, node.id, response_id_select) > 0:
            return node
        for downstream_node in self._downstream_nodes(session, node):
            if self._text_count(session, downstream_node.id, response_id_select) > 0:
                return downstream_node
        return None

    def _downstream_nodes(self, session, node: QuestionNode) -> list[QuestionNode]:
        seen = {node.id}
        frontier = [node.id]
        downstream: list[QuestionNode] = []

        while frontier:
            source_id = frontier.pop(0)
            candidates = self._direct_child_nodes(session, node.survey_version_id, source_id)
            candidates.extend(self._edge_target_nodes(session, node.survey_version_id, source_id))
            candidates.sort(key=lambda candidate: candidate.ordinal)

            for candidate in candidates:
                if candidate.id in seen:
                    continue
                seen.add(candidate.id)
                downstream.append(candidate)
                frontier.append(candidate.id)

        return downstream

    @staticmethod
    def _direct_child_nodes(
        session,
        survey_version_id: str,
        parent_question_id: str,
    ) -> list[QuestionNode]:
        return session.scalars(
            select(QuestionNode)
            .where(QuestionNode.survey_version_id == survey_version_id)
            .where(QuestionNode.parent_question_id == parent_question_id)
            .order_by(QuestionNode.ordinal)
        ).all()

    @staticmethod
    def _edge_target_nodes(
        session,
        survey_version_id: str,
        source_question_id: str,
    ) -> list[QuestionNode]:
        target_ids = session.scalars(
            select(QuestionEdge.target_question_id)
            .where(QuestionEdge.survey_version_id == survey_version_id)
            .where(QuestionEdge.source_question_id == source_question_id)
        ).all()
        if not target_ids:
            return []
        return session.scalars(
            select(QuestionNode)
            .where(QuestionNode.id.in_(target_ids))
            .order_by(QuestionNode.ordinal)
        ).all()

    def _matching_llm_task(
        self,
        session,
        period_key: str,
        *,
        question_id: str,
        question_name: str,
    ) -> LlmTask | None:
        tasks = session.scalars(select(LlmTask).order_by(LlmTask.id)).all()
        matches: list[tuple[datetime, str, LlmTask]] = []
        for task in tasks:
            scope = task.input_scope_json or {}
            task_question_id = scope.get("question_id")
            task_question_name = scope.get("question_name")
            task_period = scope.get("period_key")
            same_question = task_question_id == question_id or (
                task_question_id is None and task_question_name == question_name
            )
            if not same_question or task_period not in {period_key, "multi_month"}:
                continue
            raw_output = self._latest_raw_output(session, task.id)
            matches.append((raw_output.created_at if raw_output else datetime.min, task.id, task))

        if not matches:
            return None
        return max(matches, key=lambda item: (item[0], item[1]))[2]

    @staticmethod
    def _latest_raw_output(session, task_id: str) -> LlmRawOutput | None:
        return session.scalars(
            select(LlmRawOutput)
            .where(LlmRawOutput.llm_task_id == task_id)
            .order_by(LlmRawOutput.created_at.desc(), LlmRawOutput.id.desc())
        ).first()

    def _theme_summary(
        self,
        session,
        raw_output: LlmRawOutput | None,
    ) -> tuple[list[dict[str, Any]], int]:
        if raw_output is None:
            return [], 0

        parsed_rows = session.execute(
            select(SemanticExtraction.extraction_json, SemanticExtraction.confidence)
            .where(SemanticExtraction.llm_raw_output_id == raw_output.id)
            .order_by(SemanticExtraction.id)
        ).all()
        items = [
            {**extraction_json, "confidence": confidence}
            for extraction_json, confidence in parsed_rows
            if isinstance(extraction_json, dict)
        ]
        if not items:
            raw_items = raw_output.raw_output_json.get("items", [])
            items = [item for item in raw_items if isinstance(item, dict)]

        grouped: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        counts: Counter[tuple[str, str, str, str]] = Counter()
        for item in items:
            key = (
                str(item.get("theme") or "未归类"),
                str(item.get("subtheme") or ""),
                str(item.get("severity") or ""),
                str(item.get("sentiment") or ""),
            )
            counts[key] += 1
            grouped.setdefault(
                key,
                {
                    "theme": key[0],
                    "subtheme": key[1],
                    "severity": key[2],
                    "sentiment": key[3],
                    "evidence_text": item.get("evidence_text") or "",
                    "confidence": item.get("confidence"),
                },
            )

        themes = []
        for key, count in counts.most_common(8):
            summary = grouped[key]
            summary["count"] = count
            themes.append(summary)
        return themes, len(items)

    def _evidence_set(
        self,
        *,
        scope_id: str,
        object_summary: AnalysisObjectSummary,
        driver_result: DriverResultSummary,
        semantic_summary: SemanticSummary,
        base_evidence: EvidenceSetResponse,
        score_summary: dict[str, Any],
    ) -> EvidenceSetResponse:
        generated_evidence: list[dict[str, Any]] = [
            {
                "subject_key": object_summary.object_id,
                "evidence_type": "metric_snapshot",
                "support_status": "observed",
                "summary": f"{object_summary.display_name} 当前样本数 {score_summary.get('n', 0)}。",
                "payload": {
                    "object_id": object_summary.object_id,
                    "display_name": object_summary.display_name,
                    "score_summary": score_summary,
                },
            }
        ]
        if driver_result.result:
            top_coefficients = (
                driver_result.result.get("model", {}).get("coefficients", [])
                if isinstance(driver_result.result, dict)
                else []
            )
            generated_evidence.append(
                {
                    "subject_key": object_summary.object_id,
                    "evidence_type": "driver_diagnostic",
                    "support_status": "observed" if driver_result.available else "limited",
                    "summary": "已生成对象与目标评分之间的驱动诊断。",
                    "payload": {
                        "target_display_name": driver_result.target_display_name,
                        "feature_count": driver_result.feature_count,
                        "sample_count": driver_result.result.get("n"),
                        "top_coefficients": top_coefficients[:5],
                    },
                }
            )
        if semantic_summary.unit:
            generated_evidence.append(
                {
                    "subject_key": object_summary.object_id,
                    "evidence_type": "semantic_unit",
                    "support_status": "observed" if semantic_summary.available else "pending",
                    "summary": "已按单月单主观题原则形成 LLM 语义分析单元。",
                    "payload": {
                        "llm_task_id": semantic_summary.llm_task_id,
                        "item_count": semantic_summary.item_count,
                        "themes": semantic_summary.themes[:5],
                        "unit_key": semantic_summary.unit.get("unit_key"),
                    },
                }
            )

        issue_candidates = list(base_evidence.issue_candidates)
        low_rate = score_summary.get("low_rate_0_8")
        if isinstance(low_rate, float) and low_rate >= 0.3:
            issue_candidates.append(
                {
                    "subject_key": object_summary.object_id,
                    "issue_candidate_id": f"metric-low-score:{object_summary.object_id}",
                    "title": f"{object_summary.display_name} 0-8 分样本占比较高",
                    "payload": {
                        "low_rate_0_8": low_rate,
                        "mean": score_summary.get("mean"),
                        "nps_like": score_summary.get("nps_like"),
                    },
                }
            )
        if semantic_summary.themes:
            top_theme = semantic_summary.themes[0]
            issue_candidates.append(
                {
                    "subject_key": object_summary.object_id,
                    "issue_candidate_id": f"semantic-top-theme:{object_summary.object_id}",
                    "title": f"主观反馈高频主题：{top_theme.get('theme')}",
                    "payload": top_theme,
                }
            )

        return EvidenceSetResponse(
            scope=base_evidence.scope,
            subject_key=scope_id,
            evidence=[*base_evidence.evidence, *generated_evidence],
            issue_candidates=issue_candidates,
        )

    @staticmethod
    def _harness_link(
        *,
        period_key: str,
        object_summary: AnalysisObjectSummary,
        driver_result: DriverResultSummary,
        semantic_summary: SemanticSummary,
    ) -> HarnessLink:
        return HarnessLink(
            available=semantic_summary.llm_task_id is not None,
            reason=None
            if semantic_summary.llm_task_id is not None
            else "当前对象尚无可打开的 LLM 任务追踪，但已暴露调用单元和输入策略。",
            llm_task_id=semantic_summary.llm_task_id,
            transparent_fields=[
                "period_key",
                "analysis_object",
                "answer_bundle",
                "driver_result",
                "semantic_unit",
                "llm_task_id",
            ],
            context={
                "period_key": period_key,
                "analysis_object": object_summary.model_dump(),
                "driver_target": driver_result.target_display_name,
                "semantic_unit_key": (
                    semantic_summary.unit or {}
                ).get("unit_key"),
                "llm_policy": "one_month_one_open_question",
            },
        )

    @staticmethod
    def _score_count(session, question_id: str, response_id_select) -> int:
        return session.scalar(
            select(func.count(AnswerScore.id))
            .where(AnswerScore.question_node_id == question_id)
            .where(AnswerScore.response_id.in_(response_id_select))
        ) or 0

    @staticmethod
    def _text_count(session, question_id: str, response_id_select) -> int:
        return session.scalar(
            select(func.count(AnswerText.id))
            .where(AnswerText.question_node_id == question_id)
            .where(AnswerText.response_id.in_(response_id_select))
        ) or 0

    @staticmethod
    def _score_series(session, question_id: str, response_ids: list[str]) -> list[float | None]:
        rows = session.execute(
            select(AnswerScore.response_id, AnswerScore.score_value).where(
                AnswerScore.question_node_id == question_id,
                AnswerScore.response_id.in_(response_ids),
            )
        ).all()
        score_by_response_id = {response_id: score for response_id, score in rows}
        return [score_by_response_id.get(response_id) for response_id in response_ids]

    @classmethod
    def _response_ids(cls, session, survey_version_id: str, period_key: str) -> list[str]:
        return session.scalars(cls._response_id_select(survey_version_id, period_key)).all()

    @staticmethod
    def _response_id_select(survey_version_id: str, period_key: str):
        month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
        return select(Response.id).where(
            Response.survey_version_id == survey_version_id,
            month_expr == period_key,
        )

    @staticmethod
    def _scope_id(survey_version_id: str, period_key: str) -> str:
        return f"{survey_version_id}:month:{period_key}"
