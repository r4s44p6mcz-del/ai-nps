from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nps_platform.config import PROJECT_ROOT


@dataclass(frozen=True)
class PromptCatalogEntry:
    prompt_key: str
    version: str
    template_text: str
    output_schema_json: dict[str, Any]
    path: Path


class FilePromptCatalog:
    def __init__(self, catalog_path: Path | None = None):
        self.catalog_path = catalog_path or PROJECT_ROOT / "configs" / "prompts" / "catalog.json"

    def get(self, prompt_key: str, version: str) -> PromptCatalogEntry:
        catalog = self._read_catalog()
        for item in catalog.get("prompts", []):
            if item.get("prompt_key") == prompt_key and item.get("version") == version:
                prompt_path = self.catalog_path.parent / str(item["path"])
                return PromptCatalogEntry(
                    prompt_key=prompt_key,
                    version=version,
                    template_text=prompt_path.read_text(encoding="utf-8"),
                    output_schema_json=dict(item.get("output_schema_json") or {}),
                    path=prompt_path,
                )
        raise KeyError(f"Prompt not found: {prompt_key}@{version}")

    def _read_catalog(self) -> dict[str, Any]:
        with self.catalog_path.open(encoding="utf-8") as file:
            catalog = json.load(file)
        if not isinstance(catalog, dict):
            raise ValueError("Prompt catalog must be a JSON object")
        return catalog
