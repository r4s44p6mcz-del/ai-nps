from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile


HEADERS = [
    "SourceID",
    "车辆型号",
    "综合您的整体体验，您有多大可能推荐阿维塔？",
    "您选择的【提升后增加推荐意愿】的方面有哪些？",
    "产品体验",
    "您选择【产品体验】的原因",
    "您对“续航补能”是否满意？",
    "您认为“续航补能”哪些方面让您不满意？",
]

ROWS = [
    [
        "s1",
        "阿维塔12",
        8,
        "产品体验",
        7,
        "续航补能",
        6,
        "高速续航打折，充电速度不稳定",
    ],
    ["s2", "阿维塔07", 10, "", 10, "", 9, ""],
]


def _column_name(index: int) -> str:
    name = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        name = chr(65 + remainder) + name
    return name


def _cell_xml(row_index: int, column_index: int, value: object) -> str:
    if value == "":
        return ""
    cell_ref = f"{_column_name(column_index)}{row_index}"
    if isinstance(value, int | float):
        return f'<c r="{cell_ref}"><v>{value}</v></c>'
    return (
        f'<c r="{cell_ref}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>'
    )


def _shared_cell_xml(row_index: int, column_index: int, shared_string_index: int) -> str:
    cell_ref = f"{_column_name(column_index)}{row_index}"
    return f'<c r="{cell_ref}" t="s"><v>{shared_string_index}</v></c>'


def _number_cell_xml(row_index: int, column_index: int, value: int | float) -> str:
    cell_ref = f"{_column_name(column_index)}{row_index}"
    return f'<c r="{cell_ref}"><v>{value}</v></c>'


def _sheet_xml() -> str:
    data_rows = [HEADERS, *ROWS]
    row_xml = []
    for row_index, row in enumerate(data_rows, start=1):
        cells = "".join(
            _cell_xml(row_index, column_index, value)
            for column_index, value in enumerate(row, start=1)
        )
        row_xml.append(f'<row r="{row_index}">{cells}</row>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(row_xml)}</sheetData>"
        "</worksheet>"
    )


def _complex_first_sheet_xml() -> str:
    rows = [
        '<row r="1">'
        f"{_shared_cell_xml(1, 1, 0)}"
        f"{_shared_cell_xml(1, 2, 1)}"
        "</row>",
        '<row r="2">'
        f"{_shared_cell_xml(2, 1, 2)}"
        f"{_shared_cell_xml(2, 2, 3)}"
        "</row>",
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(rows)}</sheetData>"
        "</worksheet>"
    )


def _complex_second_sheet_xml() -> str:
    header_cells = [_shared_cell_xml(1, 1, 4), _shared_cell_xml(1, 2, 5)]
    header_cells.extend(_shared_cell_xml(1, column_index, 6) for column_index in range(3, 27))
    header_cells.append(_shared_cell_xml(1, 27, 7))
    rows = [
        f'<row r="1">{"".join(header_cells)}</row>',
        '<row r="2">'
        f"{_shared_cell_xml(2, 1, 8)}"
        f"{_number_cell_xml(2, 27, 42)}"
        "</row>",
        '<row r="3">'
        f"{_shared_cell_xml(3, 1, 9)}"
        f"{_shared_cell_xml(3, 2, 10)}"
        f"{_number_cell_xml(3, 27, 43)}"
        "</row>",
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(rows)}</sheetData>"
        "</worksheet>"
    )


def _shared_strings_xml(values: list[str]) -> str:
    items = "".join(f"<si><t>{escape(value)}</t></si>" for value in values)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'count="{len(values)}" uniqueCount="{len(values)}">{items}</sst>'
    )


def make_excel_fixture(path: Path) -> Path:
    with ZipFile(path, "w", ZIP_DEFLATED) as workbook:
        workbook.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>",
        )
        workbook.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        workbook.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="4月总体" sheetId="1" r:id="rId1"/></sheets>'
            "</workbook>",
        )
        workbook.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            "</Relationships>",
        )
        workbook.writestr("xl/worksheets/sheet1.xml", _sheet_xml())
    return path


def make_complex_excel_fixture(path: Path) -> Path:
    shared_strings = [
        "SourceID",
        "来自共享字符串",
        "s-shared",
        "共享字符串值",
        "SourceID",
        "缺失列",
        "填充列",
        "AA列",
        "s-aa-1",
        "s-aa-2",
        "present",
    ]
    with ZipFile(path, "w", ZIP_DEFLATED) as workbook:
        workbook.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
            '<Override PartName="/xl/worksheets/shared.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/worksheets/wide.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>",
        )
        workbook.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        workbook.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets>'
            '<sheet name="AA列测试" sheetId="1" r:id="rId10"/>'
            '<sheet name="共享字符串" sheetId="2" r:id="rId2"/>'
            "</sheets>"
            "</workbook>",
        )
        workbook.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/shared.xml"/>'
            '<Relationship Id="rId10" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/wide.xml"/>'
            "</Relationships>",
        )
        workbook.writestr("xl/sharedStrings.xml", _shared_strings_xml(shared_strings))
        workbook.writestr("xl/worksheets/shared.xml", _complex_first_sheet_xml())
        workbook.writestr("xl/worksheets/wide.xml", _complex_second_sheet_xml())
    return path
