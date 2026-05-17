from __future__ import annotations

import re
from dataclasses import dataclass

from nps_platform.business.column_refs import column_letter_to_index
from nps_platform.business.config import BusinessConfig, GroupFieldConfig
from nps_platform.importers.excel_importer import SheetProfile, WorkbookProfile

GROUP_KINDS = {
    "root",
    "domain",
    "routing_domain",
    "conditional_domain",
    "diagnostic_domain",
    "product_attribute",
    "product_attribute_basis",
}

ROLE_ANSWER_TYPES = {
    "nps": "NPS_SCORE",
    "recommendation_reason_text": "TEXT",
    "recommendation_reason_enum_array": "ENUM_ARRAY",
    "improvement_opportunity_enum_array": "ENUM_ARRAY",
    "subjective_feedback_text": "TEXT",
    "routing_single_enum": "SINGLE_ENUM",
    "resolution_status_single_enum": "SINGLE_ENUM",
    "quality_issue_text": "TEXT",
    "quality_concern_text": "TEXT",
    "judgment_basis_enum_array": "ENUM_ARRAY",
    "dissatisfaction_feedback_text": "TEXT",
}

REQUIRED_GROUP_CODES = {
    "overall",
    "sales_service",
    "delivery_service",
    "after_sales",
    "maintenance_service",
    "after_sales_support",
    "brand_image",
    "product_quality",
    "actual_quality_issue",
    "quality_concern",
    "product_experience",
    "exterior_interior_design",
    "exterior_design",
    "interior_design",
    "endurance_recharge",
    "endurance_range",
    "endurance_energy_consumption",
    "charging_experience",
    "external_discharge",
    "space_comfort",
    "static_hmi_comfort",
    "entry_exit_experience",
    "seat_experience",
    "passenger_space",
    "climate_experience",
    "storage_space",
    "driving_experience",
    "driving_basic_quality",
    "dynamic_hmi_comfort",
    "cabin_quietness",
    "ride_comfort",
    "visibility",
    "handling_stability",
    "braking_experience",
    "power_experience",
    "steering_experience",
    "interior_exterior_quality",
    "interior_quality",
    "exterior_quality",
    "operation_quality",
    "smart_space",
    "mobile_app_remote",
    "electrical_hardware",
    "voice_interaction",
    "ui_ux",
    "visual_interaction",
    "map_navigation",
    "screen_interaction",
    "scenario_experience",
    "ecosystem_connection",
    "ota_upgrade",
    "adas",
    "driving_assistance",
    "parking_assistance",
    "health_safety",
    "active_safety",
    "passive_safety",
    "health_experience",
}

REQUIRED_FIELD_CODES = {
    "overall_nps",
    "overall_recommendation_reason_text",
    "overall_recommendation_reason_options",
    "overall_improvement_opportunities",
    "sales_service_nps",
    "sales_service_recommendation_reasons",
    "sales_service_improvement_opportunities",
    "sales_service_feedback",
    "delivery_service_nps",
    "delivery_service_recommendation_reasons",
    "delivery_service_improvement_opportunities",
    "delivery_service_feedback",
    "has_maintenance_visit",
    "maintenance_service_nps",
    "maintenance_service_recommendation_reasons",
    "maintenance_service_improvement_opportunities",
    "maintenance_service_feedback",
    "after_sales_support_nps",
    "after_sales_support_recommendation_reasons",
    "after_sales_support_improvement_opportunities",
    "after_sales_support_feedback",
    "brand_image_nps",
    "brand_image_recommendation_reasons",
    "brand_image_improvement_opportunities",
    "brand_image_feedback",
    "product_quality_reason",
    "quality_issue_resolution_status",
    "actual_quality_issue_text",
    "quality_concern_text",
    "product_experience_nps",
    "product_experience_recommendation_reasons",
    "product_experience_improvement_opportunities",
    "exterior_interior_design_nps",
    "exterior_interior_design_judgment_basis",
    "exterior_interior_design_dissatisfaction",
    "endurance_recharge_nps",
    "endurance_judgment_basis",
    "endurance_dissatisfaction",
    "space_comfort_nps",
    "space_comfort_judgment_basis",
    "space_comfort_dissatisfaction",
    "driving_experience_nps",
    "driving_experience_judgment_basis",
    "driving_experience_dissatisfaction",
    "interior_exterior_quality_nps",
    "interior_exterior_quality_judgment_basis",
    "interior_exterior_quality_dissatisfaction",
    "smart_space_nps",
    "smart_space_judgment_basis",
    "smart_space_dissatisfaction",
    "adas_nps",
    "adas_judgment_basis",
    "adas_dissatisfaction",
    "health_safety_nps",
    "health_safety_judgment_basis",
    "health_safety_dissatisfaction",
}


class BusinessConfigValidationError(ValueError):
    pass


@dataclass(frozen=True)
class BusinessConfigValidationReport:
    source_sheet_name: str
    response_count: int
    group_count: int
    field_count: int
    route_count: int
    group_codes: list[str]


def validate_business_config(
    config: BusinessConfig,
    workbook: WorkbookProfile,
) -> BusinessConfigValidationReport:
    sheet = _source_sheet(config, workbook)
    headers_by_index = {column.column_index: column.column_name for column in sheet.columns}

    identity = config.identity.get("survey_dispatch_id")
    if identity is None:
        raise BusinessConfigValidationError("Missing identity.survey_dispatch_id")
    _assert_column(sheet, identity.source_column_letter, identity.source_column_name)
    _assert_unique_required_identity(sheet, identity.source_column_name)

    group_codes = [group.group_code for group in config.groups]
    if len(set(group_codes)) != len(group_codes):
        raise BusinessConfigValidationError("Group codes must be unique")
    if sum(1 for group in config.groups if group.group_kind == "root") != 1:
        raise BusinessConfigValidationError("Exactly one root group is required")

    group_code_set = set(group_codes)
    _assert_required_groups(group_code_set)
    for group in config.groups:
        if group.group_kind not in GROUP_KINDS:
            raise BusinessConfigValidationError(f"Invalid group_kind: {group.group_kind}")
        if group.parent_group_code and group.parent_group_code not in group_code_set:
            raise BusinessConfigValidationError(
                f"Unknown parent_group_code {group.parent_group_code!r}"
            )
    _assert_acyclic(config)

    field_codes: set[str] = set()
    field_count = 0
    for group in config.groups:
        for field in group.fields:
            field_count += 1
            if field.field_code in field_codes:
                raise BusinessConfigValidationError(
                    f"Duplicate field_code {field.field_code!r}"
                )
            field_codes.add(field.field_code)
            _assert_group_field(sheet, headers_by_index, field, identity.source_column_name)
    _assert_required_fields(field_codes)

    for route in config.routes:
        if route.owner_group not in group_code_set:
            raise BusinessConfigValidationError(f"Unknown route owner_group {route.owner_group!r}")
        if route.source_field not in field_codes:
            raise BusinessConfigValidationError(
                f"Unknown route source_field {route.source_field!r}"
            )
        for target in [*route.trigger, *route.skip]:
            if target not in group_code_set:
                raise BusinessConfigValidationError(f"Unknown route target group {target!r}")
        _assert_condition_fields(route.condition, field_codes)

    _assert_sensitive_attributes(config)
    _assert_materialization_rules(config, sheet)

    return BusinessConfigValidationReport(
        source_sheet_name=sheet.sheet_name,
        response_count=sheet.row_count,
        group_count=len(config.groups),
        field_count=field_count,
        route_count=len(config.routes),
        group_codes=group_codes,
    )


def _assert_required_groups(group_code_set: set[str]) -> None:
    missing = sorted(REQUIRED_GROUP_CODES - group_code_set)
    if missing:
        raise BusinessConfigValidationError(f"Missing required group(s): {', '.join(missing)}")


def _assert_required_fields(field_codes: set[str]) -> None:
    missing = sorted(REQUIRED_FIELD_CODES - field_codes)
    if missing:
        raise BusinessConfigValidationError(f"Missing required field(s): {', '.join(missing)}")


def _source_sheet(config: BusinessConfig, workbook: WorkbookProfile) -> SheetProfile:
    for sheet in workbook.sheets:
        if sheet.sheet_name == config.model.source_sheet_name:
            return sheet
    raise BusinessConfigValidationError(
        f"Workbook does not contain source sheet {config.model.source_sheet_name!r}"
    )


def _assert_column(sheet: SheetProfile, letter: str, expected_name: str | None) -> None:
    index = column_letter_to_index(letter)
    try:
        column = sheet.columns[index]
    except IndexError as exc:
        raise BusinessConfigValidationError(f"Column {letter} does not exist") from exc
    if expected_name is not None and column.column_name != expected_name:
        raise BusinessConfigValidationError(
            f"Column {letter} expected {expected_name!r}, got {column.column_name!r}"
        )


def _assert_unique_required_identity(sheet: SheetProfile, column_name: str) -> None:
    values = [str(row.get(column_name) or "").strip() for row in sheet.rows]
    missing = [value for value in values if not value]
    if missing:
        raise BusinessConfigValidationError("问卷下发ID must be non-empty")
    if len(set(values)) != len(values):
        raise BusinessConfigValidationError("问卷下发ID must be globally unique")


def _assert_acyclic(config: BusinessConfig) -> None:
    parent_by_code = {group.group_code: group.parent_group_code for group in config.groups}
    for group_code in parent_by_code:
        seen: set[str] = set()
        cursor = group_code
        while parent_by_code.get(cursor):
            cursor = parent_by_code[cursor] or ""
            if cursor in seen:
                raise BusinessConfigValidationError("Group hierarchy contains a cycle")
            seen.add(cursor)


def _assert_group_field(
    sheet: SheetProfile,
    headers_by_index: dict[int, str],
    field: GroupFieldConfig,
    identity_column_name: str,
) -> None:
    index = column_letter_to_index(field.source_column_letter)
    actual_name = headers_by_index.get(index)
    if actual_name is None:
        raise BusinessConfigValidationError(f"Column {field.source_column_letter} does not exist")
    if field.source_column_name is not None and actual_name != field.source_column_name:
        raise BusinessConfigValidationError(
            f"Field {field.field_code} column {field.source_column_letter} expected "
            f"{field.source_column_name!r}, got {actual_name!r}"
        )
    if actual_name == identity_column_name:
        raise BusinessConfigValidationError("问卷下发ID cannot be configured as a group field")

    expected_answer_type = ROLE_ANSWER_TYPES.get(field.field_role)
    if expected_answer_type is None:
        raise BusinessConfigValidationError(f"Invalid field_role {field.field_role!r}")
    if field.answer_type != expected_answer_type:
        raise BusinessConfigValidationError(
            f"Field {field.field_code} role {field.field_role} requires "
            f"{expected_answer_type}, got {field.answer_type}"
        )
    if field.answer_type == "ENUM_ARRAY" and not field.parser.get("split_by"):
        raise BusinessConfigValidationError(
            f"Field {field.field_code} must declare parser.split_by"
        )


def _assert_sensitive_attributes(config: BusinessConfig) -> None:
    collection = config.attributes.get("collection", {})
    profile = config.attributes.get("profile", {})
    ip = collection.get("ip_address")
    customer = profile.get("customer_number")
    if ip is None or ip.privacy_level != "sensitive":
        raise BusinessConfigValidationError("ip_address must be declared sensitive")
    if customer is None or customer.privacy_level != "quasi_identifier":
        raise BusinessConfigValidationError("customer_number must be quasi_identifier")
    if not customer.high_cardinality:
        raise BusinessConfigValidationError("customer_number must be high_cardinality")


def _assert_condition_fields(condition: dict, field_codes: set[str]) -> None:
    if "all" in condition:
        for item in condition["all"]:
            _assert_condition_fields(item, field_codes)
    field_code = condition.get("field")
    if field_code and field_code not in field_codes:
        raise BusinessConfigValidationError(
            f"Unknown route condition field {field_code!r}"
        )


def _assert_materialization_rules(config: BusinessConfig, sheet: SheetProfile) -> None:
    field_by_code = {
        field.field_code: field
        for group in config.groups
        for field in group.fields
    }
    for group in config.groups:
        if group.group_kind != "product_attribute_basis":
            continue
        source_field_code = group.materialization_rule.get("source_field")
        option_value = group.materialization_rule.get("option_value")
        if not source_field_code or not option_value:
            raise BusinessConfigValidationError(
                f"Group {group.group_code} must declare materialization source_field "
                "and option_value"
            )
        source_field = field_by_code.get(source_field_code)
        if source_field is None:
            raise BusinessConfigValidationError(
                f"Unknown materialization source_field {source_field_code!r}"
            )
        if source_field.answer_type != "ENUM_ARRAY":
            raise BusinessConfigValidationError(
                f"Materialization source_field {source_field_code!r} must be ENUM_ARRAY"
            )
        observed = _observed_normalized_options(sheet, source_field)
        normalized_option = _normalize_option_value(str(option_value))
        if normalized_option not in observed:
            raise BusinessConfigValidationError(
                f"Unknown materialization option {option_value!r} for field {source_field_code!r}"
            )


def _observed_normalized_options(
    sheet: SheetProfile,
    field: GroupFieldConfig,
) -> set[str]:
    if not field.source_column_name:
        return set()
    split_by = field.parser.get("split_by", ",")
    observed: set[str] = set()
    for row in sheet.rows:
        value = row.get(field.source_column_name)
        if value is None or str(value).strip() == "":
            continue
        for item in str(value).split(split_by):
            if item.strip():
                observed.add(_normalize_option_value(item))
    return observed


def _normalize_option_value(value: str) -> str:
    normalized = re.sub(r"\s+", " ", value.strip())
    if "（" in normalized:
        return normalized.split("（", 1)[0].strip()
    if "(" in normalized:
        return normalized.split("(", 1)[0].strip()
    return normalized
