from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any

from nps_platform.business.column_refs import column_letter_to_index
from nps_platform.business.config import BusinessConfig
from nps_platform.business.domain import (
    BusinessAnswer,
    BusinessAttributeField,
    BusinessChoiceItem,
    BusinessField,
    BusinessFieldState,
    BusinessGroup,
    BusinessGroupState,
    BusinessModel,
    BusinessOption,
    BusinessResponse,
    BusinessRouteRule,
    BusinessRouteTarget,
)
from nps_platform.importers.excel_importer import SheetProfile


def build_business_model(config: BusinessConfig, sheet: SheetProfile) -> BusinessModel:
    attribute_fields = _build_attribute_fields(config, sheet)
    groups = _build_groups(config)
    fields = _build_fields(config)
    options = _build_options(config, sheet)
    route_rules = _build_route_rules(config)
    return BusinessModel(
        model_key=config.model.model_key,
        version=config.model.version,
        source_sheet_name=config.model.source_sheet_name,
        attribute_fields=attribute_fields,
        groups=groups,
        fields=fields,
        options=options,
        route_rules=route_rules,
    )


def build_business_response(
    model: BusinessModel,
    row: dict[str, Any],
    source_row_no: int,
) -> BusinessResponse:
    identity_name = "问卷下发ID"
    survey_dispatch_id = str(row.get(identity_name) or "").strip()
    attributes = _parse_attributes(model, row)
    answers = _parse_answers(model, row)
    answers_by_field = {answer.field_code: answer for answer in answers}
    group_states = _compute_group_states(model, row, answers_by_field, attributes)
    field_states = _compute_field_states(
        model,
        row,
        answers_by_field,
        group_states,
        attributes,
    )
    group_states = _with_answer_states(model, group_states, field_states)

    return BusinessResponse(
        survey_dispatch_id=survey_dispatch_id,
        source_row_no=source_row_no,
        raw_payload=row,
        attributes=attributes,
        group_states=group_states,
        field_states=field_states,
        answers=answers,
    )


def _build_attribute_fields(
    config: BusinessConfig,
    sheet: SheetProfile,
) -> list[BusinessAttributeField]:
    fields: list[BusinessAttributeField] = []
    ordinal = 1
    for attribute_group, items in config.attributes.items():
        for target_column, item in items.items():
            index = column_letter_to_index(item.source_column_letter)
            source_name = item.source_column_name or sheet.columns[index].column_name
            fields.append(
                BusinessAttributeField(
                    attribute_code=target_column,
                    attribute_group=attribute_group,
                    target_column=target_column,
                    source_column_letter=item.source_column_letter,
                    source_column_index=index,
                    source_column_name=source_name,
                    parser=item.parser,
                    privacy_level=item.privacy_level,
                    is_high_cardinality=item.high_cardinality,
                    ordinal=ordinal,
                )
            )
            ordinal += 1
    return fields


def _build_groups(config: BusinessConfig) -> list[BusinessGroup]:
    configured = {group.group_code: group for group in config.groups}
    groups: list[BusinessGroup] = []
    for ordinal, group in enumerate(config.groups, start=1):
        path = _group_path(group.group_code, configured)
        groups.append(
            BusinessGroup(
                group_code=group.group_code,
                group_kind=group.group_kind,
                name=group.name,
                business_domain=group.business_domain,
                parent_group_code=group.parent_group_code,
                group_path=path,
                depth=len(path) - 1,
                ordinal=group.ordinal or ordinal,
                materialization_rule=group.materialization_rule,
            )
        )
    return groups


def _group_path(group_code: str, configured) -> list[str]:
    group = configured[group_code]
    if not group.parent_group_code:
        return [group.name]
    return [*_group_path(group.parent_group_code, configured), group.name]


def _build_fields(config: BusinessConfig) -> list[BusinessField]:
    fields: list[BusinessField] = []
    for group in config.groups:
        for ordinal, field in enumerate(group.fields, start=1):
            fields.append(
                BusinessField(
                    field_code=field.field_code,
                    group_code=group.group_code,
                    field_collection=field.field_collection,
                    field_role=field.field_role,
                    question_intent=field.question_intent,
                    answer_type=field.answer_type,
                    source_sheet_name=config.model.source_sheet_name,
                    source_column_letter=field.source_column_letter,
                    source_column_index=column_letter_to_index(field.source_column_letter),
                    source_column_name=field.source_column_name or "",
                    parser=field.parser,
                    semantic_boundary=field.semantic_boundary,
                    effective_from=field.effective_from,
                    effective_to=field.effective_to,
                    ordinal=field.ordinal or ordinal,
                )
            )
    return fields


def _build_options(config: BusinessConfig, sheet: SheetProfile) -> list[BusinessOption]:
    fields = _build_fields(config)
    options: list[BusinessOption] = []
    for field in fields:
        if field.answer_type not in {"SINGLE_ENUM", "ENUM_ARRAY"}:
            continue
        seen: dict[str, str] = {}
        for row in sheet.rows:
            value = row.get(field.source_column_name)
            if not _has_value(value):
                continue
            values = _split_values(
                str(value),
                field.parser.get("split_by") if field.parser else None,
            )
            for raw in values:
                normalized = _normalize_option(raw)
                seen.setdefault(normalized, raw.strip())
        for ordinal, (normalized, raw) in enumerate(seen.items(), start=1):
            options.append(
                BusinessOption(
                    option_code=_option_code(field.field_code, normalized),
                    field_code=field.field_code,
                    raw_option_value=raw,
                    normalized_option_value=normalized,
                    display_label=normalized,
                    taxonomy_code=None,
                    is_other=normalized.startswith("其他"),
                    ordinal=ordinal,
                )
            )
    return options


def _build_route_rules(config: BusinessConfig) -> list[BusinessRouteRule]:
    rules: list[BusinessRouteRule] = []
    for route in config.routes:
        rules.append(
            BusinessRouteRule(
                rule_code=route.rule_code,
                owner_group_code=route.owner_group,
                source_field_code=route.source_field,
                condition=route.condition,
                targets=[
                    *[
                        BusinessRouteTarget(
                            target_group_code=target,
                            effect="trigger",
                            state_reason_code=route.rule_code,
                        )
                        for target in route.trigger
                    ],
                    *[
                        BusinessRouteTarget(
                            target_group_code=target,
                            effect="skip",
                            state_reason_code=route.rule_code,
                        )
                        for target in route.skip
                    ],
                ],
                survey_version_scope=route.survey_version_scope,
                effective_from=route.effective_from,
                effective_to=route.effective_to,
                confidence=route.confidence,
                evidence=route.evidence,
            )
        )
    return rules


def _parse_attributes(model: BusinessModel, row: dict[str, Any]) -> dict[str, Any]:
    attributes: dict[str, Any] = {}
    for field in model.attribute_fields:
        attributes[field.target_column] = _parse_attribute_value(
            row.get(field.source_column_name),
            field.parser,
        )
    return attributes


def _parse_attribute_value(value: Any, parser: str) -> Any:
    if not _has_value(value):
        return None
    if parser == "datetime":
        return _parse_datetime_attribute(value)
    if parser == "integer":
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None
    if parser == "number":
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    return value


def _parse_datetime_attribute(value: Any) -> str | None:
    parsed = _parse_datetime(value)
    return parsed.isoformat() if parsed else None


def _parse_answers(model: BusinessModel, row: dict[str, Any]) -> list[BusinessAnswer]:
    answers: list[BusinessAnswer] = []
    for field in model.fields:
        value = row.get(field.source_column_name)
        if not _has_value(value):
            continue
        raw = str(value).strip()
        if field.answer_type == "NPS_SCORE":
            answers.append(
                BusinessAnswer(
                    field_code=field.field_code,
                    group_code=field.group_code,
                    answer_type=field.answer_type,
                    raw_value=raw,
                    normalized_value=raw,
                    numeric_value=float(value),
                )
            )
        elif field.answer_type == "TEXT":
            answers.append(
                BusinessAnswer(
                    field_code=field.field_code,
                    group_code=field.group_code,
                    answer_type=field.answer_type,
                    raw_value=raw,
                    normalized_value=raw,
                    text_value=raw,
                )
            )
        elif field.answer_type == "SINGLE_ENUM":
            normalized = _normalize_option(raw)
            answers.append(
                BusinessAnswer(
                    field_code=field.field_code,
                    group_code=field.group_code,
                    answer_type=field.answer_type,
                    raw_value=raw,
                    normalized_value=normalized,
                    single_option_code=_find_option_code(model, field.field_code, normalized),
                )
            )
        elif field.answer_type == "ENUM_ARRAY":
            values = _split_values(raw, field.parser.get("split_by", ","))
            choice_items = [
                BusinessChoiceItem(
                    option_code=_find_option_code(
                        model,
                        field.field_code,
                        _normalize_option(item),
                    ),
                    raw_option_value=item,
                    normalized_option_value=_normalize_option(item),
                    ordinal=ordinal,
                )
                for ordinal, item in enumerate(values, start=1)
            ]
            answers.append(
                BusinessAnswer(
                    field_code=field.field_code,
                    group_code=field.group_code,
                    answer_type=field.answer_type,
                    raw_value=raw,
                    normalized_value=",".join(
                        item.normalized_option_value for item in choice_items
                    ),
                    choice_items=choice_items,
                )
            )
    return answers


def _compute_group_states(
    model: BusinessModel,
    row: dict[str, Any],
    answers_by_field: dict[str, BusinessAnswer],
    attributes: dict[str, Any],
) -> dict[str, BusinessGroupState]:
    states: dict[str, BusinessGroupState] = {}
    for group in model.groups:
        if group.group_kind == "product_attribute_basis":
            reach_state = _basis_reach_state(group, answers_by_field)
            reason = {"source": "materialization_rule"}
        else:
            fields = model.fields_for_group(group.group_code)
            base_reached = group.group_kind in {
                "root",
                "domain",
                "routing_domain",
                "product_attribute",
            }
            has_answer = any(field.field_code in answers_by_field for field in fields)
            has_in_version_field = any(_field_in_version(field, attributes) for field in fields)
            if base_reached and fields and not has_in_version_field and not has_answer:
                reach_state = "not_reached"
                reason = {"source": "field_version", "state": "not_in_version"}
            else:
                reach_state = "reached" if base_reached or has_answer else "not_reached"
                reason = {"source": "default"}

        states[group.group_code] = BusinessGroupState(
            group_code=group.group_code,
            reach_state=reach_state,
            answer_state="unanswered",
            reason=reason,
        )

    for rule in model.route_rules:
        if not _route_applies(model, rule, answers_by_field, attributes):
            continue
        for target in rule.targets:
            existing = states[target.target_group_code]
            reach_state = "reached" if target.effect == "trigger" else "not_reached"
            states[target.target_group_code] = BusinessGroupState(
                group_code=target.target_group_code,
                reach_state=reach_state,
                answer_state=existing.answer_state,
                trigger_rule_code=rule.rule_code,
                reason={"source": "route_rule", "rule_code": rule.rule_code},
            )

    return states


def _basis_reach_state(
    group: BusinessGroup,
    answers_by_field: dict[str, BusinessAnswer],
) -> str:
    source_field = group.materialization_rule.get("source_field")
    option_value = group.materialization_rule.get("option_value")
    if not source_field or not option_value:
        return "not_reached"
    answer = answers_by_field.get(source_field)
    if not answer:
        return "not_reached"
    return (
        "reached"
        if any(
            _option_matches(item.normalized_option_value, option_value)
            for item in answer.choice_items
        )
        else "not_reached"
    )


def _route_applies(
    model: BusinessModel,
    rule: BusinessRouteRule,
    answers_by_field: dict[str, BusinessAnswer],
    attributes: dict[str, Any],
) -> bool:
    source_answer = answers_by_field.get(rule.source_field_code)
    if not source_answer:
        return False
    submitted_at = _parse_datetime(attributes.get("submitted_at"))
    if rule.effective_from and submitted_at and submitted_at < _parse_datetime(rule.effective_from):
        return False
    if rule.effective_to and submitted_at and submitted_at > _parse_datetime(rule.effective_to):
        return False
    return _condition_matches(model, rule.condition, source_answer, answers_by_field)


def _condition_matches(
    model: BusinessModel,
    condition: dict[str, Any],
    source_answer: BusinessAnswer,
    answers_by_field: dict[str, BusinessAnswer],
) -> bool:
    if "equals" in condition:
        return source_answer.normalized_value == condition["equals"]
    if "contains" in condition:
        return any(
            _option_matches(item.normalized_option_value, condition["contains"])
            for item in source_answer.choice_items
        )
    if "all" in condition:
        return all(
            _condition_matches(model, item, source_answer, answers_by_field)
            for item in condition["all"]
        )
    if "score_between" in condition:
        field_code = condition.get("field")
        answer = answers_by_field.get(field_code) if field_code else source_answer
        if answer is None or answer.numeric_value is None:
            return False
        low, high = condition["score_between"]
        return low <= answer.numeric_value <= high
    return False


def _compute_field_states(
    model: BusinessModel,
    row: dict[str, Any],
    answers_by_field: dict[str, BusinessAnswer],
    group_states: dict[str, BusinessGroupState],
    attributes: dict[str, Any],
) -> dict[str, BusinessFieldState]:
    states: dict[str, BusinessFieldState] = {}
    for field in model.fields:
        group_state = group_states[field.group_code]
        if field.field_code in answers_by_field:
            state = "answered"
            reason = {"group_reach_state": group_state.reach_state}
        elif not _field_in_version(field, attributes):
            state = "not_in_version"
            reason = {
                "group_reach_state": group_state.reach_state,
                "effective_from": field.effective_from,
                "effective_to": field.effective_to,
            }
        elif group_state.reach_state == "reached":
            state = "reached_unanswered"
            reason = {"group_reach_state": group_state.reach_state}
        else:
            state = "not_reached"
            reason = {"group_reach_state": group_state.reach_state}
        states[field.field_code] = BusinessFieldState(
            field_code=field.field_code,
            state=state,
            reason=reason,
        )
    return states


def _with_answer_states(
    model: BusinessModel,
    group_states: dict[str, BusinessGroupState],
    field_states: dict[str, BusinessFieldState],
) -> dict[str, BusinessGroupState]:
    updated: dict[str, BusinessGroupState] = {}
    for group_code, state in group_states.items():
        fields = model.fields_for_group(group_code)
        if not fields:
            answer_state = "no_answer_fields"
        else:
            answered_count = sum(
                1
                for field in fields
                if field_states[field.field_code].state == "answered"
            )
            if answered_count == len(fields):
                answer_state = "answered"
            elif answered_count > 0:
                answer_state = "partial"
            else:
                answer_state = "unanswered"
        updated[group_code] = BusinessGroupState(
            group_code=state.group_code,
            reach_state=state.reach_state,
            answer_state=answer_state,
            trigger_rule_code=state.trigger_rule_code,
            reason=state.reason,
        )
    return updated


def _has_value(value: Any) -> bool:
    return value is not None and str(value).strip() != ""


def _split_values(value: str, split_by: str | None = ",") -> list[str]:
    if not split_by:
        return [value.strip()] if value.strip() else []
    return [item.strip() for item in value.split(split_by) if item.strip()]


def _normalize_option(value: str) -> str:
    normalized = re.sub(r"\s+", " ", value.strip())
    if "（" in normalized:
        return normalized.split("（", 1)[0].strip()
    if "(" in normalized:
        return normalized.split("(", 1)[0].strip()
    return normalized


def _option_code(field_code: str, normalized: str) -> str:
    slug = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "_", normalized).strip("_")
    return f"{field_code}:{slug or 'option'}"


def _find_option_code(model: BusinessModel, field_code: str, normalized: str) -> str | None:
    for option in model.options_by_field.get(field_code, []):
        if _option_matches(option.normalized_option_value, normalized):
            return option.option_code
    return None


def _option_matches(actual: str, expected: str) -> bool:
    return actual == expected


def _parse_datetime(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, int | float) and not isinstance(value, bool):
        return datetime(1899, 12, 30) + timedelta(days=float(value))
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def _field_in_version(field: BusinessField, attributes: dict[str, Any]) -> bool:
    if not field.effective_from and not field.effective_to:
        return True
    submitted_at = _parse_datetime(attributes.get("submitted_at")) or _parse_month_start(
        attributes.get("submitted_month")
    )
    if submitted_at is None:
        return True
    effective_from = _parse_datetime(field.effective_from)
    effective_to = _parse_datetime(field.effective_to)
    if effective_from and submitted_at < effective_from:
        return False
    if effective_to and submitted_at > effective_to:
        return False
    return True


def _parse_month_start(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(f"{value}-01")
    except ValueError:
        return None
