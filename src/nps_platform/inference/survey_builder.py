from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from nps_platform.importers.excel_importer import SheetProfile
from nps_platform.inference.analysis_hierarchy import infer_analysis_metadata
from nps_platform.inference.path_templates import ENDURANCE_EDGE_CONDITIONS, ENDURANCE_PATH_NAMES
from nps_platform.inference.question_rules import QuestionProfile, infer_question_profile


@dataclass(frozen=True)
class InferredEdge:
    source_display_name: str
    target_display_name: str
    edge_type: str
    condition: dict[str, Any]
    confidence: float


@dataclass(frozen=True)
class SurveyStructure:
    period_key: str
    sheet_name: str
    nodes: list[QuestionProfile]
    edges: list[InferredEdge]
    endurance_path: list[QuestionProfile]
    missing_path_names: list[str]
    duplicate_display_names: dict[str, list[str]]


def build_survey_structure(sheet: SheetProfile, period_key: str) -> SurveyStructure:
    base_nodes = [
        infer_question_profile(column.column_name, column.sample_values)
        for column in sheet.columns
    ]
    nodes = []
    for node in base_nodes:
        metadata = infer_analysis_metadata(node)
        nodes.append(
            replace(
                node,
                analysis_level=metadata.analysis_level,
                parent_display_name=metadata.parent_display_name,
                comparable_group=metadata.comparable_group,
                business_domain=metadata.business_domain,
                survey_path=metadata.survey_path,
            )
        )
    duplicate_display_names: dict[str, list[str]] = {}
    display_name_sources: dict[str, list[str]] = {}
    by_display_name: dict[str, QuestionProfile] = {}
    for node in nodes:
        display_name_sources.setdefault(node.display_name, []).append(node.source_column)
        by_display_name.setdefault(node.display_name, node)
    duplicate_display_names = {
        display_name: sources
        for display_name, sources in display_name_sources.items()
        if len(sources) > 1
    }

    endurance_path = [
        by_display_name[name]
        for name in ENDURANCE_PATH_NAMES
        if name in by_display_name
    ]
    missing_path_names = [
        name
        for name in ENDURANCE_PATH_NAMES
        if name not in by_display_name
    ]

    edges: list[InferredEdge] = []
    for source, target in zip(ENDURANCE_PATH_NAMES, ENDURANCE_PATH_NAMES[1:], strict=False):
        if source in by_display_name and target in by_display_name:
            edges.append(
                InferredEdge(
                    source_display_name=source,
                    target_display_name=target,
                    edge_type="branch_condition",
                    condition=ENDURANCE_EDGE_CONDITIONS.get((source, target), {}),
                    confidence=0.9,
                )
            )
    edges.extend(
        edge
        for edge in _build_hierarchy_edges(nodes)
        if (edge.source_display_name, edge.target_display_name, edge.edge_type)
        not in {
            (existing.source_display_name, existing.target_display_name, existing.edge_type)
            for existing in edges
        }
    )

    return SurveyStructure(
        period_key=period_key,
        sheet_name=sheet.sheet_name,
        nodes=nodes,
        edges=edges,
        endurance_path=endurance_path,
        missing_path_names=missing_path_names,
        duplicate_display_names=duplicate_display_names,
    )


def _build_hierarchy_edges(nodes: list[QuestionProfile]) -> list[InferredEdge]:
    by_display_name = {node.display_name: node for node in nodes}
    edges: list[InferredEdge] = []
    seen: set[tuple[str, str, str]] = set()
    for node in nodes:
        parent = node.parent_display_name
        if not parent or parent not in by_display_name:
            continue
        key = (parent, node.display_name, "hierarchy_inferred")
        if key in seen:
            continue
        seen.add(key)
        edges.append(
            InferredEdge(
                source_display_name=parent,
                target_display_name=node.display_name,
                edge_type="hierarchy_inferred",
                condition={
                    "rule": "metadata_parent",
                    "source": "analysis_hierarchy",
                },
                confidence=min(node.confidence, 0.82),
            )
        )
    return edges
