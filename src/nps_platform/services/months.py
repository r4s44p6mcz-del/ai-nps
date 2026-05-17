from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.analysis.metrics import score_metrics
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import AnswerScore, QuestionNode, Response
from nps_platform.schemas.workbench import MetricSnapshot, MonthDashboardResponse, MonthSummary
from nps_platform.services.analysis_objects import AnalysisObjectService


class MonthService:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.session_factory = make_session_factory(database_url)

    def list_months(self) -> list[MonthSummary]:
        with self.session_factory() as session:
            month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
            rows = session.execute(
                select(month_expr.label("period_key"), func.count(Response.id))
                .where(month_expr.is_not(None), month_expr != "")
                .group_by(month_expr)
                .order_by(month_expr)
            ).all()
            summaries = []
            for period_key, response_count in rows:
                survey_version_ids = session.scalars(
                    select(Response.survey_version_id)
                    .where(month_expr == period_key)
                    .distinct()
                ).all()
                if survey_version_ids:
                    question_count = session.scalar(
                        select(func.count(QuestionNode.id)).where(
                            QuestionNode.survey_version_id.in_(survey_version_ids)
                        )
                    ) or 0
                else:
                    question_count = 0
                summaries.append(
                    MonthSummary(
                        period_key=period_key,
                        response_count=response_count,
                        survey_version_ids=list(survey_version_ids),
                        question_count=question_count,
                        data_quality_warnings=[],
                    )
                )
            return summaries

    def get_dashboard(self, period_key: str) -> MonthDashboardResponse:
        object_service = AnalysisObjectService(self.database_url)
        objects = object_service.list_objects(period_key)
        overall = next((item for item in objects if item.analysis_level == "overall" and item.has_score), None)
        boards = [item for item in objects if item.analysis_level == "board" and item.has_score]
        with self.session_factory() as session:
            overall_metric = self._metric_for(session, period_key, overall) if overall else None
            board_metrics = [self._metric_for(session, period_key, item) for item in boards]
        month = next((item for item in self.list_months() if item.period_key == period_key), None)
        if month is None:
            raise ValueError(f"Unknown period_key: {period_key}")
        return MonthDashboardResponse(
            period_key=period_key,
            response_count=month.response_count,
            overall=overall_metric,
            board_metrics=board_metrics,
            data_quality_warnings=month.data_quality_warnings,
        )

    def _metric_for(self, session, period_key: str, item) -> MetricSnapshot:
        response_ids = select(Response.id).where(
            Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN) == period_key
        )
        scores = session.scalars(
            select(AnswerScore.score_value).where(
                AnswerScore.question_node_id == item.question_id,
                AnswerScore.response_id.in_(response_ids),
            )
        ).all()
        return MetricSnapshot(
            object_id=item.object_id,
            display_name=item.display_name,
            analysis_level=item.analysis_level,
            comparable_group=item.comparable_group,
            metric=score_metrics(scores),
        )
