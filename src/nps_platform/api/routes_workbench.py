from __future__ import annotations

from fastapi import APIRouter, HTTPException

from nps_platform.config import Settings
from nps_platform.schemas.workbench import (
    AnalysisObjectSummary,
    AnswerBundleResponse,
    EvidenceSetResponse,
    MonthDashboardResponse,
    MonthSummary,
    ModuleSummary,
    QuestionSummary,
    ScopeSummary,
    SurveyTreeResponse,
)
from nps_platform.services.analysis_objects import AnalysisObjectService
from nps_platform.services.months import MonthService
from nps_platform.services.workbench import WorkbenchService

router = APIRouter(prefix="/api", tags=["workbench"])


def service() -> WorkbenchService:
    return WorkbenchService(Settings().database_url)


def month_service() -> MonthService:
    return MonthService(Settings().database_url)


def analysis_object_service() -> AnalysisObjectService:
    return AnalysisObjectService(Settings().database_url)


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


@router.get("/months/{period_key}/analysis-objects", response_model=list[AnalysisObjectSummary])
def list_analysis_objects(period_key: str) -> list[AnalysisObjectSummary]:
    return analysis_object_service().list_objects(period_key)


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


@router.get("/scopes/{scope_id}/modules/{module_key}/questions", response_model=list[QuestionSummary])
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


@router.get("/scopes/{scope_id}/questions/{question_id}/bundle", response_model=AnswerBundleResponse)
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
