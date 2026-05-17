from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from nps_platform.config import Settings
from nps_platform.llm.providers import LlmProviderConfigurationError
from nps_platform.schemas.workbench import (
    AnalysisObjectDetailResponse,
    AnalysisObjectSummary,
    AnswerBundleResponse,
    DataObjectDetail,
    DataObjectRowsPage,
    DataObjectSummary,
    EvidenceSetResponse,
    HarnessTraceDetail,
    ModuleSummary,
    MonthDashboardResponse,
    MonthSummary,
    QuestionSummary,
    RawAnswerPage,
    RelatedAnalysisObjectsResponse,
    ScopeSummary,
    SemanticRunRequest,
    SemanticRunResponse,
    SqlCopilotRequest,
    SqlCopilotResponse,
    StructureGap,
    SurveyContextResponse,
    SurveyTreeResponse,
)
from nps_platform.services.analysis_details import AnalysisDetailService
from nps_platform.services.analysis_objects import AnalysisObjectService
from nps_platform.services.data_objects import DataObjectService
from nps_platform.services.model_runs import ModelRunService
from nps_platform.services.months import MonthService
from nps_platform.services.raw_answers import RawAnswerService
from nps_platform.services.semantic_runs import SemanticRunService, SemanticRunValidationError
from nps_platform.services.sql_copilot import SqlCopilotService
from nps_platform.services.structure_gaps import StructureGapService
from nps_platform.services.survey_context import SurveyContextService
from nps_platform.services.workbench import WorkbenchService

router = APIRouter(prefix="/api", tags=["workbench"])


def service() -> WorkbenchService:
    return WorkbenchService(Settings().database_url)


def month_service() -> MonthService:
    return MonthService(Settings().database_url)


def analysis_object_service() -> AnalysisObjectService:
    return AnalysisObjectService(Settings().database_url)


def analysis_detail_service() -> AnalysisDetailService:
    return AnalysisDetailService(Settings().database_url)


def semantic_run_service() -> SemanticRunService:
    return SemanticRunService(Settings())


def survey_context_service() -> SurveyContextService:
    return SurveyContextService(Settings().database_url)


def raw_answer_service() -> RawAnswerService:
    return RawAnswerService(Settings().database_url)


def model_run_service() -> ModelRunService:
    return ModelRunService(Settings().database_url)


def structure_gap_service() -> StructureGapService:
    return StructureGapService(Settings().database_url)


def data_object_service() -> DataObjectService:
    return DataObjectService(Settings().database_url)


def sql_copilot_service() -> SqlCopilotService:
    return SqlCopilotService(Settings().database_url)


def not_found(exc: ValueError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.get("/scopes", response_model=list[ScopeSummary])
def list_scopes() -> list[ScopeSummary]:
    return service().list_scopes()


@router.get("/months", response_model=list[MonthSummary])
def list_months() -> list[MonthSummary]:
    return month_service().list_months()


@router.get("/months/{period_key}/dashboard", response_model=MonthDashboardResponse)
def get_month_dashboard(period_key: str) -> MonthDashboardResponse:
    try:
        return month_service().get_dashboard(period_key)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/months/{period_key}/survey-context", response_model=SurveyContextResponse)
def get_survey_context(period_key: str) -> SurveyContextResponse:
    try:
        return survey_context_service().get_context(period_key)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/months/{period_key}/raw-answers", response_model=RawAnswerPage)
def list_raw_answers(
    period_key: str,
    question_id: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    include_audit: bool = False,
) -> RawAnswerPage:
    return raw_answer_service().list_answers(
        period_key=period_key,
        question_id=question_id,
        limit=limit,
        offset=offset,
        include_audit=include_audit,
    )


@router.get("/months/{period_key}/data-objects", response_model=list[DataObjectSummary])
def list_data_objects(period_key: str) -> list[DataObjectSummary]:
    return data_object_service().list_objects(period_key)


@router.get("/months/{period_key}/data-objects/{object_key}", response_model=DataObjectDetail)
def get_data_object(period_key: str, object_key: str) -> DataObjectDetail:
    try:
        return data_object_service().get_object(period_key, object_key)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get(
    "/months/{period_key}/data-objects/{object_key}/rows",
    response_model=DataObjectRowsPage,
)
def list_data_object_rows(
    period_key: str,
    object_key: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> DataObjectRowsPage:
    try:
        return data_object_service().list_rows(
            period_key,
            object_key,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise not_found(exc) from exc


@router.post(
    "/months/{period_key}/sql-copilot/preview",
    response_model=SqlCopilotResponse,
)
def preview_sql_copilot(
    period_key: str,
    request: SqlCopilotRequest,
) -> SqlCopilotResponse:
    try:
        return sql_copilot_service().preview(
            period_key=period_key,
            object_key=request.object_key,
            user_prompt=request.user_prompt,
            scenario_key=request.scenario_key,
        )
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/months/{period_key}/analysis-objects", response_model=list[AnalysisObjectSummary])
def list_analysis_objects(period_key: str) -> list[AnalysisObjectSummary]:
    return analysis_object_service().list_objects(period_key)


@router.get("/months/{period_key}/structure-gaps", response_model=list[StructureGap])
def list_structure_gaps(period_key: str) -> list[StructureGap]:
    return structure_gap_service().list_gaps(period_key)


@router.get(
    "/months/{period_key}/analysis-objects/{object_id}/related",
    response_model=RelatedAnalysisObjectsResponse,
)
def get_related_analysis_objects(
    period_key: str,
    object_id: str,
) -> RelatedAnalysisObjectsResponse:
    try:
        return structure_gap_service().related_objects(period_key, object_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get(
    "/months/{period_key}/analysis-objects/{object_id}/detail",
    response_model=AnalysisObjectDetailResponse,
)
def get_analysis_object_detail(period_key: str, object_id: str) -> AnalysisObjectDetailResponse:
    try:
        return analysis_detail_service().get_detail(period_key, object_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.post(
    "/months/{period_key}/analysis-objects/{object_id}/semantic-runs",
    response_model=SemanticRunResponse,
)
def run_analysis_object_semantic(
    period_key: str,
    object_id: str,
    request: SemanticRunRequest,
) -> SemanticRunResponse:
    try:
        return semantic_run_service().run(
            period_key=period_key,
            object_id=object_id,
            request=request,
        )
    except (SemanticRunValidationError, LlmProviderConfigurationError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/scopes/{scope_id}/summary", response_model=ScopeSummary)
def get_scope_summary(scope_id: str) -> ScopeSummary:
    try:
        return service().get_scope(scope_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/scopes/{scope_id}/modules", response_model=list[ModuleSummary])
def list_modules(scope_id: str) -> list[ModuleSummary]:
    try:
        return service().list_modules(scope_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get(
    "/scopes/{scope_id}/modules/{module_key}/questions",
    response_model=list[QuestionSummary],
)
def list_questions(scope_id: str, module_key: str) -> list[QuestionSummary]:
    try:
        return service().list_questions(scope_id, module_key=module_key)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/scopes/{scope_id}/survey-tree", response_model=SurveyTreeResponse)
def get_survey_tree(scope_id: str) -> SurveyTreeResponse:
    try:
        return service().get_survey_tree(scope_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get(
    "/scopes/{scope_id}/questions/{question_id}/bundle",
    response_model=AnswerBundleResponse,
)
def get_answer_bundle(scope_id: str, question_id: str) -> AnswerBundleResponse:
    try:
        return service().get_answer_bundle(scope_id, question_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/scopes/{scope_id}/evidence", response_model=EvidenceSetResponse)
def get_evidence_set(scope_id: str) -> EvidenceSetResponse:
    try:
        return service().get_evidence_set(scope_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/harness/llm-tasks/{task_id}", response_model=HarnessTraceDetail)
def get_llm_harness_trace(task_id: str) -> HarnessTraceDetail:
    try:
        return model_run_service().get_harness_trace(task_id)
    except ValueError as exc:
        raise not_found(exc) from exc
