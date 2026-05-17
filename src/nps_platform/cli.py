# ruff: noqa: B008
import json
from pathlib import Path

import typer

from nps_platform.business.config import load_business_config
from nps_platform.business.persistence import initialize_business_data
from nps_platform.business.validation import validate_business_config
from nps_platform.config import Settings
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.initialization import (
    build_initialization_preview,
    initialize_database,
    resolve_llm_resource,
)
from nps_platform.services.business import BusinessInspectionService

app = typer.Typer(help="AI Native NPS platform commands")
business_inspect_app = typer.Typer(help="Inspect nps_business facts")
app.add_typer(business_inspect_app, name="business-inspect")


@app.callback()
def main() -> None:
    pass


@app.command()
def show_config() -> None:
    settings = Settings()
    typer.echo(f"database_url={settings.database_url}")
    typer.echo(f"nps_excel_path={settings.nps_excel_path}")
    llm_resource = resolve_llm_resource(settings)
    typer.echo(f"default_llm_provider={settings.default_llm_provider}")
    typer.echo(f"active_llm_provider={llm_resource['provider']}")
    typer.echo(f"active_llm_model={llm_resource['model_name']}")
    typer.echo(
        "deepseek_api_key_configured="
        f"{llm_resource['capability'].get('api_key_configured', False)}"
    )


@app.command()
def inspect_excel(path: Path) -> None:
    profile = inspect_workbook(path)
    typer.echo(f"{profile.file_name}: {len(profile.sheets)} sheet(s)")
    for sheet in profile.sheets:
        typer.echo(f"- {sheet.sheet_name}: {sheet.row_count} rows x {sheet.column_count} columns")


@app.command()
def init_data(
    path: Path | None = typer.Option(
        None,
        "--path",
        help="Excel source path. Defaults to NPS_EXCEL_PATH from settings.",
    ),
    period_key: str | None = typer.Option(None, "--period-key"),
    sheet_name: str | None = typer.Option(None, "--sheet-name"),
    sheet_index: int = typer.Option(0, "--sheet-index"),
    preview: bool = typer.Option(False, "--preview", help="Inspect initialization plan only."),
    reset: bool = typer.Option(True, "--reset/--no-reset", help="Reset owned NPS tables first."),
) -> None:
    settings = Settings()
    excel_path = path or settings.nps_excel_path
    workbook = inspect_workbook(excel_path)
    if preview:
        payload = build_initialization_preview(
            workbook,
            sheet_name=sheet_name,
            sheet_index=sheet_index,
            period_key=period_key,
        )
    else:
        payload = initialize_database(
            settings,
            excel_path=excel_path,
            period_key=period_key,
            sheet_name=sheet_name,
            sheet_index=sheet_index,
            reset=reset,
        )
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@app.command()
def business_validate_config(
    config: Path = typer.Option(
        Path("configs/nps_business/avatr_90day_v1.yaml"),
        "--config",
        help="Business model YAML config path.",
    ),
    path: Path | None = typer.Option(
        None,
        "--path",
        help="Excel source path. Defaults to NPS_EXCEL_PATH from settings.",
    ),
) -> None:
    settings = Settings()
    workbook = inspect_workbook(path or settings.nps_excel_path)
    business_config = load_business_config(config)
    report = validate_business_config(business_config, workbook)
    typer.echo(json.dumps(report.__dict__, ensure_ascii=False, indent=2, default=str))


@app.command()
def business_init(
    config: Path = typer.Option(
        Path("configs/nps_business/avatr_90day_v1.yaml"),
        "--config",
        help="Business model YAML config path.",
    ),
    path: Path | None = typer.Option(
        None,
        "--path",
        help="Excel source path. Defaults to NPS_EXCEL_PATH from settings.",
    ),
    reset: bool = typer.Option(False, "--reset/--no-reset", help="Reset nps_business first."),
) -> None:
    payload = initialize_business_data(
        Settings(),
        config_path=config,
        excel_path=path,
        reset=reset,
    )
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


def _business_inspection_service() -> BusinessInspectionService:
    return BusinessInspectionService(Settings().database_url)


@business_inspect_app.command("months")
def business_inspect_months() -> None:
    payload = [item.model_dump() for item in _business_inspection_service().list_months()]
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@business_inspect_app.command("groups")
def business_inspect_groups(
    month: str | None = typer.Option(None, "--month"),
    kind: str | None = typer.Option(None, "--kind"),
) -> None:
    payload = [
        item.model_dump()
        for item in _business_inspection_service().list_groups(month=month, kind=kind)
    ]
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@business_inspect_app.command("group")
def business_inspect_group(group_id: str = typer.Option(..., "--group-id")) -> None:
    payload = _business_inspection_service().get_group(group_id).model_dump()
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@business_inspect_app.command("children")
def business_inspect_children(group_id: str = typer.Option(..., "--group-id")) -> None:
    payload = [
        item.model_dump()
        for item in _business_inspection_service().list_children(group_id)
    ]
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@business_inspect_app.command("parent")
def business_inspect_parent(group_id: str = typer.Option(..., "--group-id")) -> None:
    payload = _business_inspection_service().get_parent(group_id).model_dump()
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@business_inspect_app.command("fields")
def business_inspect_fields(group_id: str = typer.Option(..., "--group-id")) -> None:
    payload = [
        item.model_dump()
        for item in _business_inspection_service().list_fields(group_id)
    ]
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@business_inspect_app.command("responses")
def business_inspect_responses(
    group_id: str = typer.Option(..., "--group-id"),
    month: str | None = typer.Option(None, "--month"),
    state: str | None = typer.Option(None, "--state"),
    limit: int = typer.Option(100, "--limit", min=1, max=500),
    offset: int = typer.Option(0, "--offset", min=0),
) -> None:
    payload = _business_inspection_service().list_group_responses(
        group_id,
        month=month,
        state=state,
        limit=limit,
        offset=offset,
    )
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@business_inspect_app.command("trace")
def business_inspect_trace(
    survey_dispatch_id: str = typer.Option(..., "--survey-dispatch-id"),
) -> None:
    payload = _business_inspection_service().trace_response(survey_dispatch_id).model_dump()
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run("nps_platform.api.app:app", host=host, port=port, reload=True)


if __name__ == "__main__":
    app()
