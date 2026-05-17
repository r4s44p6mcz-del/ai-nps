from __future__ import annotations

from sqlalchemy import select

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.inference.path_templates import ENDURANCE_PATH_NAMES
from nps_platform.models.core import QuestionEdge, QuestionNode, Response
from nps_platform.schemas.workbench import (
    AnalysisObjectSummary,
    RelatedAnalysisObjectsResponse,
    StructureGap,
)
from nps_platform.services.analysis_objects import AnalysisObjectService


class StructureGapService:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.session_factory = make_session_factory(database_url)
        self.analysis_objects = AnalysisObjectService(database_url)

    def find_object_by_display_name(
        self,
        period_key: str,
        display_name: str,
    ) -> AnalysisObjectSummary:
        for item in self.analysis_objects.list_objects(period_key):
            if item.display_name == display_name:
                return item
        raise ValueError(f"Unknown analysis object display_name: {display_name}")

    def related_objects(self, period_key: str, object_id: str) -> RelatedAnalysisObjectsResponse:
        objects = self.analysis_objects.list_objects(period_key)
        selected = next((item for item in objects if item.object_id == object_id), None)
        if selected is None:
            raise ValueError(f"Unknown analysis object: {object_id}")

        direct_children = [
            item
            for item in objects
            if item.object_id != object_id and item.parent_object_id == object_id
        ]
        direct_child_ids = {item.object_id for item in direct_children}
        related = [
            item
            for item in objects
            if item.object_id != object_id
            and item.object_id not in direct_child_ids
            and item.business_domain == selected.business_domain
            and item.analysis_level not in {"overall", "board"}
        ]

        relevant_gaps = [
            gap
            for gap in self.list_gaps(period_key)
            if gap.question_id == object_id or gap.business_domain == selected.business_domain
        ]
        return RelatedAnalysisObjectsResponse(
            period_key=period_key,
            selected_object_id=object_id,
            direct_children=direct_children,
            related_objects=related,
            structure_gaps=relevant_gaps,
        )

    def list_gaps(self, period_key: str) -> list[StructureGap]:
        objects = self.analysis_objects.list_objects(period_key)
        gaps: list[StructureGap] = []
        for item in objects:
            if item.analysis_level == "board" and item.answered_count == 0:
                gaps.append(
                    self._gap(
                        period_key,
                        item,
                        gap_type="zero_sample_board",
                        severity="info",
                        summary=f"{item.display_name} 在当前月份没有有效评分样本。",
                        suggested_action="在驾驶舱中标记为无样本，不参与同级 NPS 化指标比较。",
                        evidence={"answered_count": item.answered_count, "reached_count": item.reached_count},
                    )
                )
            if item.parent_object_id:
                continue
            if item.analysis_level == "text_question" and item.answered_count > 0:
                gaps.append(
                    self._gap(
                        period_key,
                        item,
                        gap_type="orphan_text_question",
                        severity="high",
                        summary=f"{item.display_name} 有主观反馈，但尚未挂接到明确上级题目。",
                        suggested_action="优先按业务域和题目语义挂接到对应板块或子域，并保留未确认归属标记。",
                        evidence={"answered_count": item.answered_count},
                    )
                )
            elif (
                item.analysis_level not in {"overall", "board"}
                and item.answered_count > 0
                and item.analysis_level != "text_question"
            ):
                gaps.append(
                    self._gap(
                        period_key,
                        item,
                        gap_type="orphan_question",
                        severity="medium",
                        summary=f"{item.display_name} 有作答记录，但没有明确父节点。",
                        suggested_action="检查问卷列名、题型和业务域规则，确认是否需要建立层级或辅助关联。",
                        evidence={"answered_count": item.answered_count},
                    )
                )
            if self._confidence(item) < 0.8:
                gaps.append(
                    self._gap(
                        period_key,
                        item,
                        gap_type="low_confidence_mapping",
                        severity="medium",
                        summary=f"{item.display_name} 的题目归属置信度低于 0.8。",
                        suggested_action="由业务人员在问卷结构页确认题型、业务域和层级归属。",
                        evidence={"confidence": self._confidence(item)},
                    )
                )

        if self._is_endurance_template_only(period_key):
            gaps.append(
                StructureGap(
                    gap_key=f"{period_key}:endurance_template_only",
                    period_key=period_key,
                    question_id=None,
                    display_name="问卷路径边仅覆盖续航补能模板",
                    analysis_level=None,
                    business_domain="全局",
                    gap_type="endurance_template_only",
                    severity="high",
                    summary="当前问卷路径边只覆盖总体体验、产品体验、续航补能链路。",
                    suggested_action="重新导入或运行通用结构推断，补齐销售、交付、售后和产品其他子域的层级关系。",
                    evidence={"template_nodes": ENDURANCE_PATH_NAMES},
                )
            )
        return gaps

    def _is_endurance_template_only(self, period_key: str) -> bool:
        with self.session_factory() as session:
            survey_version_ids = self._survey_version_ids(session, period_key)
            if not survey_version_ids:
                return False
            rows = session.execute(
                select(QuestionNode.display_name, QuestionEdge.edge_type)
                .join(
                    QuestionEdge,
                    (QuestionEdge.source_question_id == QuestionNode.id)
                    | (QuestionEdge.target_question_id == QuestionNode.id),
                )
                .where(QuestionEdge.survey_version_id.in_(survey_version_ids))
            ).all()
            if not rows:
                return False
            names = {display_name for display_name, _edge_type in rows}
            edge_types = {edge_type for _display_name, edge_type in rows}
            return names.issubset(set(ENDURANCE_PATH_NAMES)) and edge_types == {"branch_condition"}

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

    @staticmethod
    def _gap(
        period_key: str,
        item: AnalysisObjectSummary,
        *,
        gap_type: str,
        severity: str,
        summary: str,
        suggested_action: str,
        evidence: dict,
    ) -> StructureGap:
        return StructureGap(
            gap_key=f"{period_key}:{gap_type}:{item.object_id}",
            period_key=period_key,
            question_id=item.question_id,
            display_name=item.display_name,
            analysis_level=item.analysis_level,
            business_domain=item.business_domain,
            gap_type=gap_type,
            severity=severity,
            summary=summary,
            suggested_action=suggested_action,
            evidence=evidence,
        )

    @staticmethod
    def _confidence(item: AnalysisObjectSummary) -> float:
        return 1.0
