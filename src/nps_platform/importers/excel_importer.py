from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from zipfile import ZipFile


@dataclass(frozen=True)
class ColumnProfile:
    column_index: int
    column_name: str
    inferred_type: str
    sample_values: list[Any]


@dataclass(frozen=True)
class SheetProfile:
    sheet_name: str
    row_count: int
    column_count: int
    sheet_sha256: str
    columns: list[ColumnProfile]
    rows: list[dict[str, Any]]


@dataclass(frozen=True)
class WorkbookProfile:
    file_name: str
    file_path: str
    file_sha256: str
    sheets: list[SheetProfile]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _clean_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str) and value == "":
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    type_name = type(value).__name__
    module_name = type(value).__module__
    if type_name in {"NAType", "NaTType"}:
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if module_name.startswith("pandas.") and hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "item") and callable(value.item):
        try:
            return _clean_value(value.item())
        except (TypeError, ValueError):
            pass
    if hasattr(value, "tolist") and callable(value.tolist) and not isinstance(value, str):
        return [_clean_value(item) for item in value.tolist()]
    if isinstance(value, list | tuple):
        return [_clean_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _clean_value(item) for key, item in value.items()}
    return value


def _infer_type(values: list[Any]) -> str:
    non_null = [value for value in values if _clean_value(value) is not None]
    if not non_null:
        return "empty"
    numeric_count = sum(isinstance(value, int | float) and not isinstance(value, bool) for value in non_null)
    if numeric_count / len(non_null) >= 0.95:
        return "number"
    lengths = sorted(len(str(value)) for value in non_null)
    median_length = lengths[len(lengths) // 2]
    if median_length >= 20:
        return "text"
    return "category"


def _sheet_sha256(sheet_name: str, columns: list[str], rows: list[dict[str, Any]]) -> str:
    payload = {
        "sheet_name": sheet_name,
        "columns": columns,
        "rows": rows,
    }
    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return _sha256_bytes(encoded)


def _read_text(zip_file: ZipFile, name: str) -> str:
    return zip_file.read(name).decode("utf-8")


def _namespace(tag: str) -> str:
    return tag.split("}", 1)[0] + "}" if tag.startswith("{") else ""


def _relationship_targets(zip_file: ZipFile) -> dict[str, str]:
    root = ET.fromstring(_read_text(zip_file, "xl/_rels/workbook.xml.rels"))
    ns = _namespace(root.tag)
    targets: dict[str, str] = {}
    for rel in root.findall(f"{ns}Relationship"):
        rel_id = rel.attrib["Id"]
        target = rel.attrib["Target"]
        if target.startswith("/"):
            targets[rel_id] = target.lstrip("/")
        else:
            targets[rel_id] = f"xl/{target}"
    return targets


def _sheet_entries(zip_file: ZipFile) -> list[tuple[str, str]]:
    root = ET.fromstring(_read_text(zip_file, "xl/workbook.xml"))
    ns = _namespace(root.tag)
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    targets = _relationship_targets(zip_file)
    entries: list[tuple[str, str]] = []
    for sheet in root.findall(f".//{ns}sheet"):
        sheet_name = sheet.attrib["name"]
        rel_id = sheet.attrib[f"{rel_ns}id"]
        entries.append((sheet_name, targets[rel_id]))
    return entries


def _shared_strings(zip_file: ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zip_file.namelist():
        return []
    root = ET.fromstring(_read_text(zip_file, "xl/sharedStrings.xml"))
    ns = _namespace(root.tag)
    values: list[str] = []
    for item in root.findall(f"{ns}si"):
        text_parts = [text.text or "" for text in item.findall(f".//{ns}t")]
        values.append("".join(text_parts))
    return values


def _column_index(cell_reference: str) -> int:
    letters = re.match(r"[A-Z]+", cell_reference.upper())
    if not letters:
        return 0
    index = 0
    for char in letters.group(0):
        index = index * 26 + ord(char) - 64
    return index - 1


def _cell_value(cell: ET.Element, ns: str, shared_strings: list[str]) -> Any:
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(text.text or "" for text in cell.findall(f".//{ns}t"))
    value_node = cell.find(f"{ns}v")
    if value_node is None or value_node.text is None:
        return None
    raw_value = value_node.text
    if cell_type == "s":
        return shared_strings[int(raw_value)]
    if cell_type == "b":
        return raw_value == "1"
    if cell_type in {"str", "e"}:
        return raw_value
    try:
        number = float(raw_value)
    except ValueError:
        return raw_value
    return int(number) if number.is_integer() else number


def _read_sheet_rows(zip_file: ZipFile, sheet_path: str, shared_strings: list[str]) -> list[list[Any]]:
    root = ET.fromstring(_read_text(zip_file, sheet_path))
    ns = _namespace(root.tag)
    rows: list[list[Any]] = []
    for row_node in root.findall(f".//{ns}sheetData/{ns}row"):
        values: list[Any] = []
        for cell in row_node.findall(f"{ns}c"):
            cell_index = _column_index(cell.attrib.get("r", ""))
            while len(values) <= cell_index:
                values.append(None)
            values[cell_index] = _clean_value(_cell_value(cell, ns, shared_strings))
        rows.append(values)
    return rows


def inspect_workbook(path: Path) -> WorkbookProfile:
    file_bytes = path.read_bytes()
    sheets: list[SheetProfile] = []

    with ZipFile(path) as zip_file:
        shared_strings = _shared_strings(zip_file)
        for sheet_name, sheet_path in _sheet_entries(zip_file):
            raw_rows = _read_sheet_rows(zip_file, sheet_path, shared_strings)
            if raw_rows:
                column_names = [str(value) for value in raw_rows[0]]
                data_rows = raw_rows[1:]
            else:
                column_names = []
                data_rows = []

            columns: list[ColumnProfile] = []
            for idx, column_name in enumerate(column_names):
                column_values = [
                    row[idx] if idx < len(row) else None
                    for row in data_rows
                ]
                samples = [
                    _clean_value(value)
                    for value in column_values
                    if _clean_value(value) is not None
                ][:5]
                columns.append(
                    ColumnProfile(
                        column_index=idx,
                        column_name=column_name,
                        inferred_type=_infer_type(column_values),
                        sample_values=samples,
                    )
                )

            rows = [
                {
                    column_name: _clean_value(row[idx] if idx < len(row) else None)
                    for idx, column_name in enumerate(column_names)
                }
                for row in data_rows
            ]
            sheets.append(
                SheetProfile(
                    sheet_name=sheet_name,
                    row_count=len(rows),
                    column_count=len(column_names),
                    sheet_sha256=_sheet_sha256(sheet_name, column_names, rows),
                    columns=columns,
                    rows=rows,
                )
            )

    return WorkbookProfile(
        file_name=path.name,
        file_path=str(path),
        file_sha256=_sha256_bytes(file_bytes),
        sheets=sheets,
    )
