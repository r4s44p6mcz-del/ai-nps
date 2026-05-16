from __future__ import annotations

from fastapi import APIRouter, HTTPException

from nps_platform.config import Settings
from nps_platform.schemas.workbench import (
    AnswerBundleResponse,
    EvidenceSetResponse,
    ModuleSummary,
    QuestionSummary,
    ScopeSummary,
    SurveyTreeResponse,
)
from nps_platform.services.workbench import WorkbenchService

router = APIRouter(prefix="/api", tags=["workbench"])


def service() -> WorkbenchService:
    return WorkbenchService(Settings().database_url)


def not_found(exc: ValueError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.get("/scopes", response_model=list[ScopeSummary])
def list_scopes() -> list[ScopeSummary]:
    return service().list_scopes()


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
