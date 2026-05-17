from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class BusinessAttributeField:
    attribute_code: str
    attribute_group: str
    target_column: str
    source_column_letter: str
    source_column_index: int
    source_column_name: str
    parser: str
    privacy_level: str
    is_high_cardinality: bool
    ordinal: int


@dataclass(frozen=True)
class BusinessGroup:
    group_code: str
    group_kind: str
    name: str
    business_domain: str
    parent_group_code: str | None
    group_path: list[str]
    depth: int
    ordinal: int
    materialization_rule: dict[str, Any]


@dataclass(frozen=True)
class BusinessField:
    field_code: str
    group_code: str
    field_collection: str
    field_role: str
    question_intent: str | None
    answer_type: str
    source_sheet_name: str
    source_column_letter: str
    source_column_index: int
    source_column_name: str
    parser: dict[str, Any]
    semantic_boundary: dict[str, Any]
    effective_from: str | None
    effective_to: str | None
    ordinal: int


@dataclass(frozen=True)
class BusinessOption:
    option_code: str
    field_code: str
    raw_option_value: str
    normalized_option_value: str
    display_label: str
    taxonomy_code: str | None
    is_other: bool
    ordinal: int


@dataclass(frozen=True)
class BusinessRouteTarget:
    target_group_code: str
    effect: str
    state_reason_code: str | None = None


@dataclass(frozen=True)
class BusinessRouteRule:
    rule_code: str
    owner_group_code: str
    source_field_code: str
    condition: dict[str, Any]
    targets: list[BusinessRouteTarget]
    survey_version_scope: str | None
    effective_from: str | None
    effective_to: str | None
    confidence: float
    evidence: dict[str, Any]


@dataclass
class BusinessModel:
    model_key: str
    version: str
    source_sheet_name: str
    attribute_fields: list[BusinessAttributeField]
    groups: list[BusinessGroup]
    fields: list[BusinessField]
    options: list[BusinessOption]
    route_rules: list[BusinessRouteRule]
    group_by_code: dict[str, BusinessGroup] = field(init=False)
    field_by_code: dict[str, BusinessField] = field(init=False)
    options_by_field: dict[str, list[BusinessOption]] = field(init=False)

    def __post_init__(self) -> None:
        self.group_by_code = {group.group_code: group for group in self.groups}
        self.field_by_code = {item.field_code: item for item in self.fields}
        options_by_field: dict[str, list[BusinessOption]] = {}
        for option in self.options:
            options_by_field.setdefault(option.field_code, []).append(option)
        self.options_by_field = options_by_field

    def children_of(self, group_code: str) -> list[BusinessGroup]:
        return [group for group in self.groups if group.parent_group_code == group_code]

    def fields_for_group(self, group_code: str) -> list[BusinessField]:
        return [field for field in self.fields if field.group_code == group_code]


@dataclass(frozen=True)
class BusinessChoiceItem:
    option_code: str | None
    raw_option_value: str
    normalized_option_value: str
    ordinal: int


@dataclass(frozen=True)
class BusinessAnswer:
    field_code: str
    group_code: str
    answer_type: str
    raw_value: str
    normalized_value: str | None = None
    numeric_value: float | None = None
    text_value: str | None = None
    single_option_code: str | None = None
    choice_items: list[BusinessChoiceItem] = field(default_factory=list)


@dataclass(frozen=True)
class BusinessGroupState:
    group_code: str
    reach_state: str
    answer_state: str
    trigger_rule_code: str | None = None
    reason: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BusinessFieldState:
    field_code: str
    state: str
    reason: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BusinessResponse:
    survey_dispatch_id: str
    source_row_no: int
    raw_payload: dict[str, Any]
    attributes: dict[str, Any]
    group_states: dict[str, BusinessGroupState]
    field_states: dict[str, BusinessFieldState]
    answers: list[BusinessAnswer]
