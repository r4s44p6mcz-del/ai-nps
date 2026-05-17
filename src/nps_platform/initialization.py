from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import re
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from nps_platform.analysis.pipeline import (
    ENDURANCE_DISSATISFACTION_COL,
    run_endurance_vertical_slice,
)
from nps_platform.config import Settings
from nps_platform.constants import MONTH_COLUMN_CANDIDATES, RESPONSE_MONTH_COLUMN, SOURCE_ATTRIBUTE_COLUMNS
from nps_platform.db import session_scope
from nps_platform.importers.excel_importer import SheetProfile, WorkbookProfile, inspect_workbook
from nps_platform.inference.survey_builder import SurveyStructure, build_survey_structure
from nps_platform.llm.prompts import SUBJECTIVE_SEMANTIC_PROMPT_V1
from nps_platform.models.ai import (
    LlmRawOutput,
    LlmTask,
    ModelRegistry,
    PipelineDefinition,
    PipelineNodeDefinition,
    PipelineNodeRun,
    PipelineRun,
    PromptRevision,
    PromptTemplate,
    SemanticExtraction,
)
from nps_platform.models.analytics import (
    CausalModelResult,
    CollinearityDiagnostic,
    DriverModelResult,
    EvidenceItem,
    IssueCandidate,
    IssueCard,
    IssueCardEvidence,
    KpiDefinition,
    KpiObservation,
    MetricResult,
    SegmentComparisonResult,
    ShapResult,
    ThemeDriftResult,
)
from nps_platform.models.core import (
    AnswerChoice,
    AnswerScore,
    AnswerText,
    ColumnMapping,
    QuestionEdge,
    QuestionNode,
    QuestionOption,
    Respondent,
    Response,
    ResponseNodeState,
    SurveyQuestionLink,
    SurveyVersion,
)
from nps_platform.models.raw import ExcelColumn, ExcelRow, ImportFile, ImportSheet
from nps_platform.models.semantic import (
    AnalysisEdge,
    AnalysisNode,
    AnalysisPeriod,
    AnalysisSubject,
    AnswerBundle,
    MetricDefinition,
)

DEFAULT_PERIOD_KEY = "2026-04"
DEFAULT_ANALYSIS_SHEET = "4月总体"


def resolve_llm_resource(settings: Settings) -> dict[str, Any]:
    provider = settings.default_llm_provider
    if provider == "fake" and settings.deepseek_api_key:
        provider = "deepseek"

    if provider == "deepseek":
        model_name = settings.deepseek_model
        capability = {
            "base_url": settings.deepseek_base_url,
            "api_key_configured": bool(settings.deepseek_api_key),
            "advanced_model_name": settings.deepseek_model_adv or None,
            "max_concurrency": settings.llm_max_concurrency,
            "batch_size": settings.llm_batch_size,
            "secret_policy": "api_key is read from environment and is never persisted",
        }
    else:
        model_name = provider
        capability = {
            "api_key_configured": False,
            "max_concurrency": settings.llm_max_concurrency,
            "batch_size": settings.llm_batch_size,
            "secret_policy": "no external provider configured",
        }

    return {
        "provider": provider,
        "model_name": model_name,
        "capability": capability,
    }


def select_sheet(workbook: WorkbookProfile, sheet_name: str) -> SheetProfile:
    for sheet in workbook.sheets:
        if sheet.sheet_name == sheet_name:
            return sheet
    available = ", ".join(sheet.sheet_name for sheet in workbook.sheets)
    raise ValueError(f"Workbook does not contain sheet {sheet_name!r}. Available sheets: {available}")


def select_analysis_sheet(
    workbook: WorkbookProfile,
    *,
    sheet_name: str | None,
    sheet_index: int = 0,
) -> SheetProfile:
    if sheet_name:
        return select_sheet(workbook, sheet_name)
    if sheet_index < 0:
        raise ValueError("sheet_index must be non-negative")
    try:
        return workbook.sheets[sheet_index]
    except IndexError as exc:
        raise ValueError(
            f"Workbook has {len(workbook.sheets)} sheet(s), cannot select sheet index {sheet_index}"
        ) from exc


def month_column_name(sheet: SheetProfile) -> str:
    column_names = {column.column_name for column in sheet.columns}
    for candidate in MONTH_COLUMN_CANDIDATES:
        if candidate in column_names:
            return candidate
    raise ValueError(
        "Workbook sheet does not contain a recognized month column. "
        f"Expected one of: {', '.join(MONTH_COLUMN_CANDIDATES)}"
    )


def unique_months_from_sheet(sheet: SheetProfile) -> list[str]:
    month_column = month_column_name(sheet)
    months = {
        str(row.get(month_column)).strip()
        for row in sheet.rows
        if row.get(month_column) is not None and str(row.get(month_column)).strip()
    }
    return sorted(months)


def _effective_period_key(sheet: SheetProfile, period_key: str | None) -> str:
    if period_key:
        return period_key
    months = unique_months_from_sheet(sheet)
    return months[0] if len(months) == 1 else "multi_month"


def _selected_sheet_workbook(workbook: WorkbookProfile, sheet: SheetProfile) -> WorkbookProfile:
    return WorkbookProfile(
        file_name=workbook.file_name,
        file_path=workbook.file_path,
        file_sha256=workbook.file_sha256,
        sheets=[sheet],
    )


def build_initialization_preview(
    workbook: WorkbookProfile,
    sheet_name: str | None = None,
    period_key: str | None = None,
    sheet_index: int = 0,
) -> dict[str, Any]:
    sheet = select_analysis_sheet(workbook, sheet_name=sheet_name, sheet_index=sheet_index)
    effective_period_key = _effective_period_key(sheet, period_key)
    selected_workbook = _selected_sheet_workbook(workbook, sheet)
    structure = build_survey_structure(sheet, period_key=effective_period_key)
    subjective_texts = _text_values(sheet.rows, ENDURANCE_DISSATISFACTION_COL)
    try:
        detected_months = unique_months_from_sheet(sheet)
        detected_month_column: str | None = month_column_name(sheet)
    except ValueError:
        if period_key is None:
            raise
        detected_months = []
        detected_month_column = None

    return {
        "file_name": workbook.file_name,
        "file_sha256": workbook.file_sha256,
        "raw": {
            "sheet_count": len(selected_workbook.sheets),
            "row_count": sum(item.row_count for item in selected_workbook.sheets),
            "column_count": sum(item.column_count for item in selected_workbook.sheets),
            "analysis_sheet_row_count": sheet.row_count,
            "analysis_sheet_column_count": sheet.column_count,
        },
        "survey": {
            "version_key": _survey_version_key(effective_period_key, sheet),
            "question_node_count": len(structure.nodes),
            "edge_count": len(structure.edges),
            "endurance_path": [node.display_name for node in structure.endurance_path],
            "missing_path_names": structure.missing_path_names,
            "duplicate_display_names": structure.duplicate_display_names,
        },
        "analysis": {
            "period_key": effective_period_key,
            "sheet_name": sheet.sheet_name,
            "month_column": detected_month_column,
            "detected_months": detected_months,
            "detected_month_count": len(detected_months),
            "llm_subjective_text_count": len(subjective_texts),
        },
    }


def initialize_database(
    settings: Settings | None = None,
    *,
    excel_path: Path | None = None,
    period_key: str | None = None,
    sheet_name: str | None = None,
    sheet_index: int = 0,
    reset: bool = True,
) -> dict[str, Any]:
    settings = settings or Settings()
    workbook = inspect_workbook(excel_path or settings.nps_excel_path)
    analysis_sheet = select_analysis_sheet(workbook, sheet_name=sheet_name, sheet_index=sheet_index)
    effective_period_key = _effective_period_key(analysis_sheet, period_key)
    selected_workbook = _selected_sheet_workbook(workbook, analysis_sheet)
    preview = build_initialization_preview(
        selected_workbook,
        sheet_name=analysis_sheet.sheet_name,
        period_key=effective_period_key,
    )
    structure = build_survey_structure(analysis_sheet, period_key=effective_period_key)
    llm_resource = resolve_llm_resource(settings)
    analysis_result = run_endurance_vertical_slice(
        analysis_sheet.rows,
        period_key=effective_period_key,
        sheet_name=analysis_sheet.sheet_name,
    )

    with session_scope(settings.database_url) as session:
        if reset:
            reset_nps_data(session)

        import_file, sheet_ids, column_ids, row_ids = _persist_raw_workbook(session, selected_workbook)
        analysis_sheet_id = sheet_ids[analysis_sheet.sheet_name]
        survey_version = _persist_survey(
            session,
            analysis_sheet,
            structure,
            analysis_sheet_id,
            column_ids[analysis_sheet.sheet_name],
            row_ids[analysis_sheet.sheet_name],
            effective_period_key,
        )
        model_registry, prompt_template, pipeline_definition, pipeline_run, llm_task = (
            _persist_ai_harness(
                session,
                settings,
                llm_resource,
                analysis_result,
                survey_version.id,
                analysis_sheet.sheet_name,
            )
        )
        subject = _persist_semantic_graph(
            session,
            effective_period_key,
            analysis_sheet.sheet_name,
            structure,
            analysis_result,
        )
        persisted_analysis = _persist_analysis_outputs(session, subject.id, analysis_result)

        session.flush()
        return {
            **preview,
            "database": {
                "reset": reset,
                "import_file_id": import_file.id,
                "analysis_sheet_id": analysis_sheet_id,
                "survey_version_id": survey_version.id,
                "analysis_subject_id": subject.id,
                "model_registry_id": model_registry.id,
                "prompt_template_id": prompt_template.id,
                "pipeline_definition_id": pipeline_definition.id,
                "pipeline_run_id": pipeline_run.id,
                "llm_task_id": llm_task.id,
                **persisted_analysis,
            },
            "llm_resource": llm_resource,
        }


def reset_nps_data(session: Session) -> None:
    tables = [
        "analytics.issue_card_evidence",
        "analytics.issue_card",
        "analytics.issue_candidate",
        "analytics.evidence_item",
        "analytics.kpi_observation",
        "analytics.kpi_definition",
        "analytics.theme_drift_result",
        "analytics.collinearity_diagnostic",
        "analytics.shap_result",
        "analytics.causal_model_result",
        "analytics.driver_model_result",
        "analytics.segment_comparison_result",
        "analytics.metric_result",
        "ai.semantic_extraction",
        "ai.llm_raw_output",
        "ai.llm_task",
        "ai.pipeline_node_run",
        "ai.pipeline_run",
        "ai.pipeline_node_definition",
        "ai.prompt_revision",
        "ai.prompt_template",
        "ai.pipeline_definition",
        "ai.model_registry",
        "semantic.analysis_edge",
        "semantic.analysis_node",
        "semantic.answer_bundle",
        "semantic.metric_definition",
        "semantic.analysis_subject",
        "semantic.analysis_period",
        "core.response_node_state",
        "core.answer_text",
        "core.answer_choice",
        "core.answer_score",
        "core.response",
        "core.respondent",
        "core.column_mapping",
        "core.question_edge",
        "core.question_option",
        "core.question_node",
        "core.survey_version",
        "raw.excel_row",
        "raw.excel_column",
        "raw.import_sheet",
        "raw.import_file",
    ]
    session.execute(text(f"TRUNCATE TABLE {', '.join(tables)} RESTART IDENTITY CASCADE"))


def _survey_version_key(period_key: str, sheet: SheetProfile) -> str:
    return f"{period_key}:{sheet.sheet_name}:{sheet.sheet_sha256[:12]}"


def _period_display_name(period_key: str) -> str:
    if re.fullmatch(r"\d{4}-\d{2}", period_key):
        year, month = period_key.split("-")
        return f"{year}年{month}月"
    return period_key


def _text_values(rows: Iterable[dict[str, Any]], column_name: str) -> list[str]:
    texts: list[str] = []
    for row in rows:
        value = row.get(column_name)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            texts.append(text)
    return texts


def _persist_raw_workbook(
    session: Session,
    workbook: WorkbookProfile,
) -> tuple[ImportFile, dict[str, str], dict[str, dict[str, str]], dict[str, list[str]]]:
    import_file = ImportFile(
        file_name=workbook.file_name,
        file_path=workbook.file_path,
        file_sha256=workbook.file_sha256,
    )
    session.add(import_file)
    session.flush()

    sheet_ids: dict[str, str] = {}
    column_ids: dict[str, dict[str, str]] = {}
    row_ids: dict[str, list[str]] = {}

    for sheet in workbook.sheets:
        import_sheet = ImportSheet(
            import_file_id=import_file.id,
            sheet_name=sheet.sheet_name,
            row_count=sheet.row_count,
            column_count=sheet.column_count,
            sheet_sha256=sheet.sheet_sha256,
        )
        session.add(import_sheet)
        session.flush()
        sheet_ids[sheet.sheet_name] = import_sheet.id

        column_ids[sheet.sheet_name] = {}
        for column in sheet.columns:
            excel_column = ExcelColumn(
                import_sheet_id=import_sheet.id,
                column_index=column.column_index,
                column_name=column.column_name,
                inferred_type=column.inferred_type,
                sample_values=column.sample_values,
            )
            session.add(excel_column)
            session.flush()
            column_ids[sheet.sheet_name][column.column_name] = excel_column.id

        row_ids[sheet.sheet_name] = []
        for row_index, row in enumerate(sheet.rows, start=2):
            excel_row = ExcelRow(
                import_sheet_id=import_sheet.id,
                row_index=row_index,
                row_json=row,
            )
            session.add(excel_row)
            session.flush()
            row_ids[sheet.sheet_name].append(excel_row.id)

    return import_file, sheet_ids, column_ids, row_ids


def _persist_survey(
    session: Session,
    sheet: SheetProfile,
    structure: SurveyStructure,
    import_sheet_id: str,
    raw_column_ids: dict[str, str],
    raw_row_ids: list[str],
    period_key: str,
) -> SurveyVersion:
    detected_month_column = month_column_name(sheet)
    survey_version = SurveyVersion(
        import_sheet_id=import_sheet_id,
        version_key=_survey_version_key(period_key, sheet),
        period_key=period_key,
    )
    session.add(survey_version)
    session.flush()

    question_by_display: dict[str, QuestionNode] = {}
    question_by_source: dict[str, QuestionNode] = {}
    for ordinal, profile in enumerate(structure.nodes, start=1):
        node = QuestionNode(
            survey_version_id=survey_version.id,
            source_column=profile.source_column,
            display_name=profile.display_name,
            module=profile.module,
            question_type=profile.question_type,
            is_score=profile.is_score,
            is_open_text=profile.is_open_text,
            ordinal=ordinal,
            confidence=profile.confidence,
            evidence_json=profile.evidence,
            analysis_level=profile.analysis_level,
            comparable_group=profile.comparable_group,
            business_domain=profile.business_domain,
            survey_path_json=profile.survey_path or [profile.display_name],
        )
        session.add(node)
        session.flush()
        question_by_source[profile.source_column] = node
        question_by_display.setdefault(profile.display_name, node)

        raw_column_id = raw_column_ids.get(profile.source_column)
        if raw_column_id:
            session.add(
                ColumnMapping(
                    survey_version_id=survey_version.id,
                    raw_column_id=raw_column_id,
                    question_node_id=node.id,
                    answer_kind=profile.question_type,
                )
            )

        if profile.question_type == "choice":
            for option_ordinal, option_value in enumerate(
                _unique_choice_values(sheet.rows, profile.source_column),
                start=1,
            ):
                session.add(
                    QuestionOption(
                        question_node_id=node.id,
                        option_value=option_value,
                        option_label=option_value,
                        ordinal=option_ordinal,
                    )
                )

    for profile in structure.nodes:
        node = question_by_source[profile.source_column]
        if profile.parent_display_name and profile.parent_display_name in question_by_display:
            node.parent_question_id = question_by_display[profile.parent_display_name].id
        node.analysis_level = profile.analysis_level
        node.comparable_group = profile.comparable_group
        node.business_domain = profile.business_domain
        node.survey_path_json = profile.survey_path or [profile.display_name]

    for edge in structure.edges:
        source = question_by_display[edge.source_display_name]
        target = question_by_display[edge.target_display_name]
        session.add(
            QuestionEdge(
                survey_version_id=survey_version.id,
                source_question_id=source.id,
                target_question_id=target.id,
                edge_type=edge.edge_type,
                condition_json=edge.condition,
                confidence=edge.confidence,
            )
        )
        if edge.edge_type == "hierarchy_inferred":
            session.add(
                SurveyQuestionLink(
                    source_question_id=source.id,
                    target_question_id=target.id,
                    link_type="hierarchy_inferred",
                    confidence=edge.confidence,
                    evidence_json={
                        "summary": (
                            f"{source.display_name} 与 {target.display_name} "
                            "的层级归属由题目文本规则推断"
                        ),
                        "source": "survey_builder",
                        "condition": edge.condition,
                    },
                )
            )

    for row_index, row in enumerate(sheet.rows):
        source_id = _source_id(row, row_index)
        attributes = _attribute_values(row, structure, month_column=detected_month_column)
        respondent = Respondent(
            natural_key=f"{period_key}:{source_id}:{row_index + 2}",
            attributes_json=attributes,
        )
        session.add(respondent)
        session.flush()

        response = Response(
            survey_version_id=survey_version.id,
            raw_row_id=raw_row_ids[row_index],
            respondent_id=respondent.id,
            source_id=source_id,
            attributes_json=attributes,
        )
        session.add(response)
        session.flush()

        for profile in structure.nodes:
            node = question_by_source[profile.source_column]
            value = row.get(profile.source_column)
            state = "answered" if _has_value(value) else "not_answered"
            session.add(
                ResponseNodeState(
                    response_id=response.id,
                    question_node_id=node.id,
                    state=state,
                )
            )
            if state != "answered":
                continue
            if profile.question_type == "score":
                score = _parse_score(value)
                if score is not None:
                    session.add(
                        AnswerScore(
                            response_id=response.id,
                            question_node_id=node.id,
                            score_value=score,
                        )
                    )
            elif profile.question_type == "open_text":
                session.add(
                    AnswerText(
                        response_id=response.id,
                        question_node_id=node.id,
                        text_value=str(value).strip(),
                    )
                )
            elif profile.question_type == "choice":
                for option_value in _split_choice_values(value):
                    session.add(
                        AnswerChoice(
                            response_id=response.id,
                            question_node_id=node.id,
                            option_value=option_value,
                            raw_value=str(value).strip(),
                        )
                    )

    return survey_version


def _persist_ai_harness(
    session: Session,
    settings: Settings,
    llm_resource: dict[str, Any],
    analysis_result: dict[str, Any],
    survey_version_id: str,
    sheet_name: str,
) -> tuple[ModelRegistry, PromptTemplate, PipelineDefinition, PipelineRun, LlmTask]:
    model_registry = ModelRegistry(
        provider=llm_resource["provider"],
        model_name=llm_resource["model_name"],
        capability_json=llm_resource["capability"],
    )
    prompt_template = PromptTemplate(
        prompt_key="subjective_semantic",
        version="v1",
        template_text=SUBJECTIVE_SEMANTIC_PROMPT_V1.strip(),
        output_schema_json={
            "top_level": "items",
            "required_fields": [
                "text",
                "theme",
                "subtheme",
                "affected_object",
                "journey_stage",
                "sentiment",
                "severity",
                "user_need",
                "evidence_span",
                "suggested_action_seed",
                "confidence",
                "taxonomy_status",
            ],
        },
    )
    pipeline_definition = PipelineDefinition(
        pipeline_key="endurance_vertical_slice_v1",
        display_name="续航补能逐级展开分析 Pipeline",
        definition_json={
            "survey_version_id": survey_version_id,
            "analysis_flow": [
                "question_path_resolution",
                "score_metric",
                "choice_distribution",
                "subjective_llm_semantic",
                "evidence_synthesis",
                "issue_card_generation",
            ],
        },
    )
    session.add_all([model_registry, prompt_template, pipeline_definition])
    session.flush()

    for ordinal, node_key in enumerate(pipeline_definition.definition_json["analysis_flow"], start=1):
        session.add(
            PipelineNodeDefinition(
                pipeline_id=pipeline_definition.id,
                node_key=node_key,
                definition_json={"ordinal": ordinal},
            )
        )

    pipeline_run = PipelineRun(pipeline_id=pipeline_definition.id, status="completed")
    session.add(pipeline_run)
    session.flush()

    for node_key in pipeline_definition.definition_json["analysis_flow"]:
        session.add(
            PipelineNodeRun(
                pipeline_run_id=pipeline_run.id,
                node_key=node_key,
                status="completed",
                payload_json={"period_key": analysis_result["period_key"]},
            )
        )
    session.flush()

    llm_task = LlmTask(
        pipeline_node_run_id=_pipeline_node_run_id(session, pipeline_run.id, "subjective_llm_semantic"),
        task_key=f"{analysis_result['period_key']}:{sheet_name}:续航补能不满意原因",
        input_scope_json={
            "unit": "月份 × sheet/问卷版本 × 主观题 × 可选分群",
            "period_key": analysis_result["period_key"],
            "sheet_name": sheet_name,
            "question_name": "续航补能不满意原因",
        },
        prompt_template_id=prompt_template.id,
        model_id=model_registry.id,
        max_concurrency=settings.llm_max_concurrency,
        batch_size=settings.llm_batch_size,
        status="completed",
    )
    session.add(llm_task)
    session.flush()

    raw_output = LlmRawOutput(
        llm_task_id=llm_task.id,
        raw_input_json=llm_task.input_scope_json,
        raw_output_json=analysis_result["llm"],
        latency_ms=0,
    )
    session.add(raw_output)
    session.flush()

    for item in analysis_result["llm"].get("items", []):
        if isinstance(item, dict):
            session.add(
                SemanticExtraction(
                    llm_raw_output_id=raw_output.id,
                    answer_text_id=None,
                    extraction_json=item,
                    confidence=float(item.get("confidence") or 0),
                )
            )

    return model_registry, prompt_template, pipeline_definition, pipeline_run, llm_task


def _persist_semantic_graph(
    session: Session,
    period_key: str,
    sheet_name: str,
    structure: SurveyStructure,
    analysis_result: dict[str, Any],
) -> AnalysisSubject:
    period = AnalysisPeriod(period_key=period_key, display_name=_period_display_name(period_key))
    subject = AnalysisSubject(
        subject_type="module_issue",
        natural_key=f"{period_key}:产品体验:续航补能",
        payload_json={
            "sheet_name": sheet_name,
            "subject": analysis_result["subject"],
            "module": "产品体验",
        },
    )
    session.add_all([period, subject])
    session.flush()

    path_nodes: list[AnalysisNode] = []
    for ordinal, question in enumerate(structure.endurance_path, start=1):
        node = AnalysisNode(
            node_type="question",
            natural_key=f"{period_key}:{sheet_name}:question:{question.display_name}",
            display_name=question.display_name,
            payload_json={
                "source_column": question.source_column,
                "module": question.module,
                "question_type": question.question_type,
                "ordinal": ordinal,
            },
            confidence=question.confidence,
            status="active",
        )
        session.add(node)
        session.flush()
        path_nodes.append(node)

    for source, target in zip(path_nodes, path_nodes[1:], strict=False):
        session.add(
            AnalysisEdge(
                source_node_id=source.id,
                target_node_id=target.id,
                edge_type="question_path",
                weight=1,
                confidence=0.9,
                method="rule_inference",
                evidence_summary="由问卷问题文本和续航补能标准路径规则推断",
                payload_json={},
            )
        )

    return subject


def _persist_analysis_outputs(
    session: Session,
    analysis_subject_id: str,
    analysis_result: dict[str, Any],
) -> dict[str, int]:
    metric_count = 0
    for metric_key, value in analysis_result["metrics"].items():
        if isinstance(value, int | float):
            session.add(
                MetricResult(
                    analysis_subject_id=analysis_subject_id,
                    metric_key=metric_key,
                    value=float(value),
                    payload_json={"period_key": analysis_result["period_key"]},
                )
            )
            metric_count += 1

    evidence_items: list[EvidenceItem] = []
    for evidence in analysis_result["evidence_matrix"]:
        item = EvidenceItem(
            analysis_subject_id=analysis_subject_id,
            evidence_type=evidence["evidence_type"],
            support_status=evidence["support_status"],
            summary=evidence["summary"],
            payload_json=evidence.get("payload") or {},
        )
        session.add(item)
        session.flush()
        evidence_items.append(item)

    issue_candidate = IssueCandidate(
        analysis_subject_id=analysis_subject_id,
        title=analysis_result["issue_card"]["title"],
        payload_json={
            "subject": analysis_result["subject"],
            "period_key": analysis_result["period_key"],
        },
    )
    session.add(issue_candidate)
    session.flush()

    issue_card = IssueCard(
        issue_candidate_id=issue_candidate.id,
        title=analysis_result["issue_card"]["title"],
        card_json=analysis_result["issue_card"],
    )
    session.add(issue_card)
    session.flush()

    for evidence in evidence_items:
        session.add(IssueCardEvidence(issue_card_id=issue_card.id, evidence_item_id=evidence.id))

    return {
        "metric_result_count": metric_count,
        "evidence_item_count": len(evidence_items),
        "issue_card_count": 1,
    }


def _pipeline_node_run_id(session: Session, pipeline_run_id: str, node_key: str) -> str | None:
    return session.scalar(
        select(PipelineNodeRun.id).where(
            PipelineNodeRun.pipeline_run_id == pipeline_run_id,
            PipelineNodeRun.node_key == node_key,
        )
    )


def _source_id(row: dict[str, Any], row_index: int) -> str:
    for key in ("SourceID", "source_id", "样本ID", "答卷编号"):
        value = row.get(key)
        if _has_value(value):
            return str(value).strip()
    return f"row-{row_index + 2}"


def _attribute_values(
    row: dict[str, Any],
    structure: SurveyStructure,
    month_column: str = RESPONSE_MONTH_COLUMN,
) -> dict[str, Any]:
    question_columns = {node.source_column for node in structure.nodes}
    attributes = {
        key: value
        for key, value in row.items()
        if key not in question_columns or key in SOURCE_ATTRIBUTE_COLUMNS
    }
    if month_column in row and _has_value(row[month_column]):
        attributes[RESPONSE_MONTH_COLUMN] = row[month_column]
    return attributes


def _has_value(value: Any) -> bool:
    return value is not None and str(value).strip() != ""


def _parse_score(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _split_choice_values(value: Any) -> list[str]:
    if not _has_value(value):
        return []
    text = str(value).strip()
    normalized = text
    for separator in ("\n", "；", ";", "，", ",", "、"):
        normalized = normalized.replace(separator, "|")
    return [item.strip() for item in normalized.split("|") if item.strip()]


def _unique_choice_values(rows: Iterable[dict[str, Any]], column_name: str) -> list[str]:
    seen: set[str] = set()
    values: list[str] = []
    for row in rows:
        for option_value in _split_choice_values(row.get(column_name)):
            if option_value not in seen:
                seen.add(option_value)
                values.append(option_value)
    return values
