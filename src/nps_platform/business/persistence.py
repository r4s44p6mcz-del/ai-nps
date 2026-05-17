from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from nps_platform.business.builder import build_business_model, build_business_response
from nps_platform.business.config import business_config_hash, load_business_config
from nps_platform.business.domain import BusinessModel as DomainBusinessModel
from nps_platform.business.validation import validate_business_config
from nps_platform.config import Settings
from nps_platform.db import Base, session_scope
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.models.business import (
    SCHEMA,
    Answer,
    AnswerChoiceItem,
    AttributeField,
    BusinessGroup,
    BusinessModel,
    BusinessResponse,
    FieldOption,
    GroupField,
    ResponseAttribute,
    ResponseFieldState,
    ResponseGroupState,
    RouteRule,
    RouteRuleTarget,
)

BUSINESS_TABLES = [
    "answer_choice_item",
    "answer",
    "response_field_state",
    "response_group_state",
    "response_attribute",
    "response",
    "route_rule_target",
    "route_rule",
    "field_option",
    "group_field",
    "business_group",
    "attribute_field",
    "business_model",
]


def initialize_business_data(
    settings: Settings | None = None,
    *,
    config_path: str | Path,
    excel_path: str | Path | None = None,
    reset: bool = False,
) -> dict[str, Any]:
    settings = settings or Settings()
    config_path = Path(config_path)
    workbook = inspect_workbook(Path(excel_path) if excel_path else settings.nps_excel_path)
    config = load_business_config(config_path)
    validate_business_config(config, workbook)
    sheet = next(
        item for item in workbook.sheets if item.sheet_name == config.model.source_sheet_name
    )
    domain_model = build_business_model(config, sheet)

    with session_scope(settings.database_url) as session:
        ensure_business_schema(session)
        if reset:
            reset_business_data(session)

        db_model = _persist_metadata(
            session,
            domain_model,
            config_hash=business_config_hash(config_path),
        )
        persisted = _persist_responses(session, db_model.id, domain_model, workbook, sheet)
        session.flush()

    return {
        "model_key": domain_model.model_key,
        "version": domain_model.version,
        "source_sheet_name": domain_model.source_sheet_name,
        "response_count": persisted["response_count"],
        "group_count": len(domain_model.groups),
        "field_count": len(domain_model.fields),
        "option_count": len(domain_model.options),
        "route_count": len(domain_model.route_rules),
    }


def ensure_business_schema(session: Session) -> None:
    session.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
    Base.metadata.create_all(
        bind=session.connection(),
        tables=[table for table in Base.metadata.sorted_tables if table.schema == SCHEMA],
    )


def reset_business_data(session: Session) -> None:
    qualified = ", ".join(f"{SCHEMA}.{table}" for table in BUSINESS_TABLES)
    session.execute(text(f"TRUNCATE TABLE {qualified} RESTART IDENTITY CASCADE"))


def _persist_metadata(
    session: Session,
    domain_model: DomainBusinessModel,
    *,
    config_hash: str,
) -> BusinessModel:
    db_model = session.scalar(
        select(BusinessModel).where(
            BusinessModel.model_key == domain_model.model_key,
            BusinessModel.version == domain_model.version,
            BusinessModel.config_hash == config_hash,
        )
    )
    if db_model is None:
        db_model = BusinessModel(
            model_key=domain_model.model_key,
            version=domain_model.version,
            source_sheet_name=domain_model.source_sheet_name,
            config_hash=config_hash,
        )
        session.add(db_model)
        session.flush()

    existing_groups = session.scalars(
        select(BusinessGroup).where(BusinessGroup.model_id == db_model.id)
    ).all()
    if existing_groups:
        return db_model

    for attribute in domain_model.attribute_fields:
        session.add(
            AttributeField(
                model_id=db_model.id,
                attribute_code=attribute.attribute_code,
                attribute_group=attribute.attribute_group,
                target_column=attribute.target_column,
                source_column_letter=attribute.source_column_letter,
                source_column_index=attribute.source_column_index,
                source_column_name=attribute.source_column_name,
                parser_json={"parser": attribute.parser},
                privacy_level=attribute.privacy_level,
                is_high_cardinality=attribute.is_high_cardinality,
                ordinal=attribute.ordinal,
            )
        )

    session.flush()
    group_by_code: dict[str, BusinessGroup] = {}
    for group in domain_model.groups:
        parent = group_by_code.get(group.parent_group_code or "")
        db_group = BusinessGroup(
            model_id=db_model.id,
            group_code=group.group_code,
            group_kind=group.group_kind,
            name=group.name,
            business_domain=group.business_domain,
            parent_group_id=parent.id if parent else None,
            parent_group_code=group.parent_group_code,
            group_path_json=group.group_path,
            depth=group.depth,
            ordinal=group.ordinal,
            materialization_rule_json=group.materialization_rule,
        )
        session.add(db_group)
        session.flush()
        group_by_code[group.group_code] = db_group

    field_by_code: dict[str, GroupField] = {}
    for field in domain_model.fields:
        db_field = GroupField(
            model_id=db_model.id,
            group_id=group_by_code[field.group_code].id,
            field_code=field.field_code,
            field_collection=field.field_collection,
            field_role=field.field_role,
            question_intent=field.question_intent,
            answer_type=field.answer_type,
            source_sheet_name=field.source_sheet_name,
            source_column_letter=field.source_column_letter,
            source_column_index=field.source_column_index,
            source_column_name=field.source_column_name,
            parser_json=field.parser,
            semantic_boundary_json=field.semantic_boundary,
            ordinal=field.ordinal,
        )
        session.add(db_field)
        session.flush()
        field_by_code[field.field_code] = db_field

    option_by_code: dict[str, FieldOption] = {}
    for option in domain_model.options:
        db_option = FieldOption(
            field_id=field_by_code[option.field_code].id,
            option_code=option.option_code,
            raw_option_value=option.raw_option_value,
            normalized_option_value=option.normalized_option_value,
            display_label=option.display_label,
            taxonomy_code=option.taxonomy_code,
            is_other=option.is_other,
            ordinal=option.ordinal,
        )
        session.add(db_option)
        session.flush()
        option_by_code[option.option_code] = db_option

    route_by_code: dict[str, RouteRule] = {}
    for rule in domain_model.route_rules:
        db_rule = RouteRule(
            model_id=db_model.id,
            owner_group_id=group_by_code[rule.owner_group_code].id,
            source_field_id=field_by_code[rule.source_field_code].id,
            rule_code=rule.rule_code,
            survey_version_scope=rule.survey_version_scope,
            effective_from=_parse_datetime(rule.effective_from),
            effective_to=_parse_datetime(rule.effective_to),
            condition_json=rule.condition,
            confidence=rule.confidence,
            evidence_json=rule.evidence,
        )
        session.add(db_rule)
        session.flush()
        route_by_code[rule.rule_code] = db_rule
        for target in rule.targets:
            session.add(
                RouteRuleTarget(
                    route_rule_id=db_rule.id,
                    target_group_id=group_by_code[target.target_group_code].id,
                    effect=target.effect,
                    state_reason_code=target.state_reason_code,
                )
            )

    return db_model


def _persist_responses(
    session: Session,
    model_id: str,
    domain_model: DomainBusinessModel,
    workbook,
    sheet,
) -> dict[str, int]:
    group_by_code = {
        item.group_code: item
        for item in session.scalars(select(BusinessGroup).where(BusinessGroup.model_id == model_id))
    }
    field_by_code = {
        item.field_code: item
        for item in session.scalars(select(GroupField).where(GroupField.model_id == model_id))
    }
    option_by_code = {
        item.option_code: item
        for item in session.scalars(
            select(FieldOption).join(GroupField, GroupField.id == FieldOption.field_id).where(
                GroupField.model_id == model_id
            )
        )
    }
    route_by_code = {
        item.rule_code: item
        for item in session.scalars(select(RouteRule).where(RouteRule.model_id == model_id))
    }
    existing_by_dispatch = {
        item.survey_dispatch_id: item
        for item in session.scalars(select(BusinessResponse))
    }

    prepared_responses = []
    for offset, row in enumerate(sheet.rows, start=2):
        business_response = build_business_response(domain_model, row, source_row_no=offset)
        response_id = _prepare_response_upsert(
            session,
            workbook,
            sheet,
            business_response,
            existing_by_dispatch,
            prepared_responses,
        )
        prepared_responses[-1]["response_id"] = response_id
        if len(prepared_responses) >= 500:
            _flush_prepared_responses(
                session,
                prepared_responses,
                group_by_code,
                field_by_code,
                option_by_code,
                route_by_code,
            )
            prepared_responses.clear()

    if prepared_responses:
        _flush_prepared_responses(
            session,
            prepared_responses,
            group_by_code,
            field_by_code,
            option_by_code,
            route_by_code,
        )
        prepared_responses.clear()

    return {"response_count": sheet.row_count}


def _prepare_response_upsert(
    session: Session,
    workbook,
    sheet,
    business_response,
    existing_by_dispatch: dict[str, BusinessResponse],
    prepared_responses: list[dict[str, Any]],
) -> str:
    db_response = existing_by_dispatch.get(business_response.survey_dispatch_id)
    if db_response is None:
        response_id = str(uuid4())
        existing_by_dispatch[business_response.survey_dispatch_id] = BusinessResponse(
            id=response_id,
            survey_dispatch_id=business_response.survey_dispatch_id,
            source_file_name=workbook.file_name,
            source_file_sha256=workbook.file_sha256,
            source_sheet_name=sheet.sheet_name,
            source_row_no=business_response.source_row_no,
            raw_payload_json=business_response.raw_payload,
        )
        prepared = {
            "is_new": True,
            "response": {
                "id": response_id,
                "survey_dispatch_id": business_response.survey_dispatch_id,
                "source_file_name": workbook.file_name,
                "source_file_sha256": workbook.file_sha256,
                "source_sheet_name": sheet.sheet_name,
                "source_row_no": business_response.source_row_no,
                "raw_payload_json": business_response.raw_payload,
            },
            "business_response": business_response,
        }
    else:
        response_id = db_response.id
        db_response.source_file_name = workbook.file_name
        db_response.source_file_sha256 = workbook.file_sha256
        db_response.source_sheet_name = sheet.sheet_name
        db_response.source_row_no = business_response.source_row_no
        db_response.raw_payload_json = business_response.raw_payload
        _delete_response_facts(session, response_id)
        prepared = {
            "is_new": False,
            "response": None,
            "business_response": business_response,
        }
    prepared_responses.append(prepared)
    return response_id


def _flush_prepared_responses(
    session: Session,
    prepared_responses: list[dict[str, Any]],
    group_by_code: dict[str, BusinessGroup],
    field_by_code: dict[str, GroupField],
    option_by_code: dict[str, FieldOption],
    route_by_code: dict[str, RouteRule],
) -> None:
    response_rows = [item["response"] for item in prepared_responses if item["is_new"]]
    if response_rows:
        session.bulk_insert_mappings(BusinessResponse, response_rows)
        session.flush()

    attribute_rows: list[dict[str, Any]] = []
    group_state_rows: list[dict[str, Any]] = []
    field_state_rows: list[dict[str, Any]] = []
    answer_rows: list[dict[str, Any]] = []
    choice_rows: list[dict[str, Any]] = []

    for item in prepared_responses:
        response_id = item["response_id"]
        business_response = item["business_response"]
        attribute_rows.append(_attribute_row(response_id, business_response))
        for state in business_response.group_states.values():
            trigger_rule = route_by_code.get(state.trigger_rule_code or "")
            group_state_rows.append(
                {
                    "id": str(uuid4()),
                    "response_id": response_id,
                    "group_id": group_by_code[state.group_code].id,
                    "reach_state": state.reach_state,
                    "answer_state": state.answer_state,
                    "trigger_rule_id": trigger_rule.id if trigger_rule else None,
                    "reason_json": state.reason,
                }
            )
        for state in business_response.field_states.values():
            field_state_rows.append(
                {
                    "id": str(uuid4()),
                    "response_id": response_id,
                    "field_id": field_by_code[state.field_code].id,
                    "state": state.state,
                    "reason_json": state.reason,
                }
            )
        for answer in business_response.answers:
            single_option = option_by_code.get(answer.single_option_code or "")
            answer_id = str(uuid4())
            answer_rows.append(
                {
                    "id": answer_id,
                    "response_id": response_id,
                    "group_id": group_by_code[answer.group_code].id,
                    "field_id": field_by_code[answer.field_code].id,
                    "answer_type": answer.answer_type,
                    "raw_value": answer.raw_value,
                    "normalized_value": answer.normalized_value,
                    "numeric_value": answer.numeric_value,
                    "text_value": answer.text_value,
                    "single_option_id": single_option.id if single_option else None,
                }
            )
            for choice in answer.choice_items:
                option = option_by_code.get(choice.option_code or "")
                if option is None:
                    continue
                choice_rows.append(
                    {
                        "id": str(uuid4()),
                        "answer_id": answer_id,
                        "option_id": option.id,
                        "raw_option_value": choice.raw_option_value,
                        "normalized_option_value": choice.normalized_option_value,
                        "ordinal": choice.ordinal,
                    }
                )

    if attribute_rows:
        session.bulk_insert_mappings(ResponseAttribute, attribute_rows)
    if group_state_rows:
        session.bulk_insert_mappings(ResponseGroupState, group_state_rows)
    if field_state_rows:
        session.bulk_insert_mappings(ResponseFieldState, field_state_rows)
    if answer_rows:
        session.bulk_insert_mappings(Answer, answer_rows)
    if choice_rows:
        session.bulk_insert_mappings(AnswerChoiceItem, choice_rows)
    session.flush()


def _attribute_row(response_id: str, business_response) -> dict[str, Any]:
    return {
        "response_id": response_id,
        "submitted_at": _parse_datetime(business_response.attributes.get("submitted_at")),
        "submitted_month": str(business_response.attributes.get("submitted_month") or ""),
        "triggered_at": _parse_datetime(business_response.attributes.get("triggered_at")),
        "answer_duration_seconds": business_response.attributes.get("answer_duration_seconds"),
        "ip_address": business_response.attributes.get("ip_address"),
        "platform_type": business_response.attributes.get("platform_type"),
        "region": business_response.attributes.get("region"),
        "city": business_response.attributes.get("city"),
        "store": business_response.attributes.get("store"),
        "vehicle_model": business_response.attributes.get("vehicle_model"),
        "gender": business_response.attributes.get("gender"),
        "age": business_response.attributes.get("age"),
        "customer_number": business_response.attributes.get("customer_number"),
        "raw_attributes_json": business_response.attributes,
    }


def _delete_response_facts(session: Session, response_id: str) -> None:
    answer_ids = list(
        session.scalars(select(Answer.id).where(Answer.response_id == response_id))
    )
    if answer_ids:
        session.execute(delete(AnswerChoiceItem).where(AnswerChoiceItem.answer_id.in_(answer_ids)))
    session.execute(delete(Answer).where(Answer.response_id == response_id))
    session.execute(delete(ResponseFieldState).where(ResponseFieldState.response_id == response_id))
    session.execute(delete(ResponseGroupState).where(ResponseGroupState.response_id == response_id))
    session.execute(delete(ResponseAttribute).where(ResponseAttribute.response_id == response_id))


def _parse_datetime(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None
