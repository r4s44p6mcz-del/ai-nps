from __future__ import annotations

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

    _assert_sensitive_attributes(config)

    return BusinessConfigValidationReport(
        source_sheet_name=sheet.sheet_name,
        response_count=sheet.row_count,
        group_count=len(config.groups),
        field_count=field_count,
        route_count=len(config.routes),
        group_codes=group_codes,
    )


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
