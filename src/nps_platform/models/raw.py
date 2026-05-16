from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class ImportFile(Base):
    __tablename__ = "import_file"
    __table_args__ = {"schema": "raw"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ImportSheet(Base):
    __tablename__ = "import_sheet"
    __table_args__ = (
        UniqueConstraint("import_file_id", "sheet_name", name="uq_import_sheet_file_sheet"),
        {"schema": "raw"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_file_id: Mapped[str] = mapped_column(ForeignKey("raw.import_file.id"), nullable=False)
    sheet_name: Mapped[str] = mapped_column(String(255), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    sheet_sha256: Mapped[str] = mapped_column(String(64), nullable=False)


class ExcelColumn(Base):
    __tablename__ = "excel_column"
    __table_args__ = (
        UniqueConstraint("import_sheet_id", "column_index", name="uq_excel_column_sheet_index"),
        {"schema": "raw"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_sheet_id: Mapped[str] = mapped_column(ForeignKey("raw.import_sheet.id"), nullable=False)
    column_index: Mapped[int] = mapped_column(Integer, nullable=False)
    column_name: Mapped[str] = mapped_column(Text, nullable=False)
    inferred_type: Mapped[str] = mapped_column(String(64), nullable=False)
    sample_values: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)


class ExcelRow(Base):
    __tablename__ = "excel_row"
    __table_args__ = (
        UniqueConstraint("import_sheet_id", "row_index", name="uq_excel_row_sheet_index"),
        {"schema": "raw"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_sheet_id: Mapped[str] = mapped_column(ForeignKey("raw.import_sheet.id"), nullable=False)
    row_index: Mapped[int] = mapped_column(Integer, nullable=False)
    row_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
