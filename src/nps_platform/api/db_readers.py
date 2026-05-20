from __future__ import annotations

from typing import Any

from sqlalchemy import desc, select

from nps_platform.analysis.pipeline import SUBJECT
from nps_platform.db import make_session_factory
from nps_platform.inference.path_templates import ENDURANCE_PATH_NAMES
from nps_platform.initialization import DEFAULT_PERIOD_KEY, resolve_llm_resource
from nps_platform.models.ai import LlmRawOutput, LlmTask, ModelRegistry
from nps_platform.models.analytics import EvidenceItem, IssueCandidate, IssueCard, MetricResult
from nps_platform.models.core import QuestionEdge, QuestionNode, SurveyVersion
from nps_platform.models.semantic import AnalysisSubject
from nps_platform.schemas.api import AiHarnessDemoResponse, SurveyPathResponse


def survey_path_from_db(database_url: str) -> SurveyPathResponse | None:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        survey_version = session.scalar(
            select(SurveyVersion)
            .where(SurveyVersion.period_key == DEFAULT_PERIOD_KEY)
            .order_by(desc(SurveyVersion.created_at))
            .limit(1)
        )
        if survey_version is None:
            return None

        nodes = session.scalars(
            select(QuestionNode)
            .where(QuestionNode.survey_version_id == survey_version.id)
            .order_by(QuestionNode.ordinal)
        ).all()
        path_nodes = [node for name in ENDURANCE_PATH_NAMES for node in nodes if node.display_name == name]
        if not path_nodes:
            return None

        node_ids = {node.id: f"q{index}" for index, node in enumerate(path_nodes, start=1)}
        by_display = {node.display_name: node for node in path_nodes}
        edges = session.scalars(
            select(QuestionEdge).where(QuestionEdge.survey_version_id == survey_version.id)
        ).all()

        return SurveyPathResponse(
            nodes=[
                {"id": node_ids[node.id], "label": node.display_name}
                for node in path_nodes
            ],
            edges=[
                {
                    "source": node_ids[by_display[source].id],
                    "target": node_ids[by_display[target].id],
                    "label": branch_condition_label(edge.condition_json),
                }
                for source, target in zip(ENDURANCE_PATH_NAMES, ENDURANCE_PATH_NAMES[1:])
                for edge in edges
                if source in by_display
                and target in by_display
                and edge.source_question_id == by_display[source].id
                and edge.target_question_id == by_display[target].id
                and edge.edge_type == "branch_condition"
            ],
        )


def endurance_analysis_from_db(database_url: str) -> dict[str, Any] | None:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        subject = session.scalar(
            select(AnalysisSubject).where(
                AnalysisSubject.natural_key == f"{DEFAULT_PERIOD_KEY}:产品体验:续航补能"
            )
        )
        if subject is None:
            return None

        metrics = {
            metric.metric_key: metric.value
            for metric in session.scalars(
                select(MetricResult).where(MetricResult.analysis_subject_id == subject.id)
            )
        }
        evidence = [
            {
                "evidence_type": item.evidence_type,
                "support_status": item.support_status,
                "summary": item.summary,
                "payload": item.payload_json,
            }
            for item in session.scalars(
                select(EvidenceItem).where(EvidenceItem.analysis_subject_id == subject.id)
            )
        ]
        issue_candidate = session.scalar(
            select(IssueCandidate).where(IssueCandidate.analysis_subject_id == subject.id).limit(1)
        )
        issue_card = None
        if issue_candidate is not None:
            issue_card = session.scalar(
                select(IssueCard).where(IssueCard.issue_candidate_id == issue_candidate.id).limit(1)
            )

        llm_output = session.scalar(
            select(LlmRawOutput)
            .join(LlmTask, LlmRawOutput.llm_task_id == LlmTask.id)
            .order_by(LlmRawOutput.id)
            .limit(1)
        )
        return {
            "period_key": DEFAULT_PERIOD_KEY,
            "subject": SUBJECT,
            "metrics": metrics,
            "llm": llm_output.raw_output_json if llm_output is not None else {"items": []},
            "evidence_matrix": evidence,
            "issue_card": issue_card.card_json if issue_card is not None else {},
        }


def harness_from_db(settings) -> AiHarnessDemoResponse | None:
    session_factory = make_session_factory(settings.database_url)
    with session_factory() as session:
        model = session.scalar(select(ModelRegistry).order_by(ModelRegistry.id).limit(1))
        if model is None:
            return None

        capability = model.capability_json
        return AiHarnessDemoResponse(
            llm_unit="月份 × sheet/问卷版本 × 主观题 × 可选分群",
            default_provider=model.provider,
            model_name=model.model_name,
            base_url=capability.get("base_url"),
            api_key_configured=capability.get("api_key_configured", False),
            max_concurrency=capability.get("max_concurrency", settings.llm_max_concurrency),
            batch_size=capability.get("batch_size", settings.llm_batch_size),
            transparent_fields=transparent_harness_fields(),
        )


def harness_from_settings(settings) -> AiHarnessDemoResponse:
    resource = resolve_llm_resource(settings)
    capability = resource["capability"]
    return AiHarnessDemoResponse(
        llm_unit="月份 × sheet/问卷版本 × 主观题 × 可选分群",
        default_provider=resource["provider"],
        model_name=resource["model_name"],
        base_url=capability.get("base_url"),
        api_key_configured=capability.get("api_key_configured", False),
        max_concurrency=capability["max_concurrency"],
        batch_size=capability["batch_size"],
        transparent_fields=transparent_harness_fields(),
    )


def transparent_harness_fields() -> list[str]:
    return [
        "prompt_template",
        "final_prompt",
        "model",
        "parameters",
        "concurrency",
        "batch_size",
        "input_scope",
        "raw_output",
        "parsed_output",
    ]


def branch_condition_label(condition: dict[str, Any]) -> str:
    if "score_range" in condition:
        score_range = condition["score_range"]
        return f"{score_range[0]}-{score_range[1]}"
    if "choice_contains" in condition:
        return f"选择 {condition['choice_contains']}"
    if condition.get("type") == "score_range":
        return f"{condition.get('min', 0)}-{condition.get('max', 10)}"
    if condition.get("type") == "choice_contains":
        return f"选择 {condition.get('value')}"
    return condition.get("type") or "关联"
