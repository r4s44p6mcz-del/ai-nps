from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from nps_platform.config import Settings
from nps_platform.schemas.business import (
    BusinessFieldSummary,
    BusinessFilterSection,
    BusinessGroupNpsSummary,
    BusinessGroupSummary,
    BusinessMonthSummary,
    BusinessNpsCatalog,
    BusinessResponseTrace,
)
from nps_platform.services.business import BusinessInspectionService

router = APIRouter(prefix="/api/business", tags=["business"])


def business_service() -> BusinessInspectionService:
    return BusinessInspectionService(Settings().database_url)


def not_found(exc: ValueError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.get("/months", response_model=list[BusinessMonthSummary])
def list_business_months() -> list[BusinessMonthSummary]:
    return business_service().list_months()


def response_attribute_filters(
    vehicle_model: str | None = None,
    region: str | None = None,
    platform_type: str | None = None,
    gender: str | None = None,
) -> dict[str, str | None]:
    return {
        "vehicle_model": vehicle_model,
        "region": region,
        "platform_type": platform_type,
        "gender": gender,
    }


@router.get("/filter-options", response_model=list[BusinessFilterSection])
def list_business_filter_options(
    month: str | None = None,
) -> list[BusinessFilterSection]:
    return business_service().list_filter_options(month=month)


@router.get("/nps-catalog", response_model=BusinessNpsCatalog)
def list_business_nps_catalog(
    month: str,
    vehicle_model: str | None = None,
    region: str | None = None,
    platform_type: str | None = None,
    gender: str | None = None,
) -> BusinessNpsCatalog:
    return business_service().list_nps_catalog(
        month=month,
        filters=response_attribute_filters(
            vehicle_model=vehicle_model,
            region=region,
            platform_type=platform_type,
            gender=gender,
        ),
    )


@router.get("/groups", response_model=list[BusinessGroupSummary])
def list_business_groups(
    month: str | None = None,
    kind: str | None = None,
    vehicle_model: str | None = None,
    region: str | None = None,
    platform_type: str | None = None,
    gender: str | None = None,
) -> list[BusinessGroupSummary]:
    return business_service().list_groups(
        month=month,
        kind=kind,
        filters=response_attribute_filters(
            vehicle_model=vehicle_model,
            region=region,
            platform_type=platform_type,
            gender=gender,
        ),
    )


@router.get("/groups/{group_id}", response_model=BusinessGroupSummary)
def get_business_group(group_id: str) -> BusinessGroupSummary:
    try:
        return business_service().get_group(group_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/groups/{group_id}/children", response_model=list[BusinessGroupSummary])
def list_business_group_children(group_id: str) -> list[BusinessGroupSummary]:
    try:
        return business_service().list_children(group_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/groups/{group_id}/parent", response_model=BusinessGroupSummary)
def get_business_group_parent(group_id: str) -> BusinessGroupSummary:
    try:
        return business_service().get_parent(group_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/groups/{group_id}/fields", response_model=list[BusinessFieldSummary])
def list_business_group_fields(group_id: str) -> list[BusinessFieldSummary]:
    try:
        return business_service().list_fields(group_id)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/groups/{group_id}/nps", response_model=BusinessGroupNpsSummary)
def get_business_group_nps(
    group_id: str,
    month: str,
    vehicle_model: str | None = None,
    region: str | None = None,
    platform_type: str | None = None,
    gender: str | None = None,
) -> BusinessGroupNpsSummary:
    try:
        return business_service().get_group_nps_summary(
            group_id,
            month=month,
            filters=response_attribute_filters(
                vehicle_model=vehicle_model,
                region=region,
                platform_type=platform_type,
                gender=gender,
            ),
        )
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/groups/{group_id}/responses", response_model=list[dict])
def list_business_group_responses(
    group_id: str,
    month: str | None = None,
    state: str | None = None,
    vehicle_model: str | None = None,
    region: str | None = None,
    platform_type: str | None = None,
    gender: str | None = None,
    include_answers: bool = False,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> list[dict]:
    try:
        return business_service().list_group_responses(
            group_id,
            month=month,
            state=state,
            filters=response_attribute_filters(
                vehicle_model=vehicle_model,
                region=region,
                platform_type=platform_type,
                gender=gender,
            ),
            include_answers=include_answers,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/responses/{survey_dispatch_id}/trace", response_model=BusinessResponseTrace)
def trace_business_response(survey_dispatch_id: str) -> BusinessResponseTrace:
    try:
        return business_service().trace_response(survey_dispatch_id)
    except ValueError as exc:
        raise not_found(exc) from exc
