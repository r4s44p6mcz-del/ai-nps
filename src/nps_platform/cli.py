import json
from pathlib import Path

import typer

from nps_platform.config import Settings
from nps_platform.initialization import (
    build_initialization_preview,
    initialize_database,
    resolve_llm_resource,
)
from nps_platform.importers.excel_importer import inspect_workbook

app = typer.Typer(help="AI Native NPS platform commands")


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
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run("nps_platform.api.app:app", host=host, port=port, reload=True)


if __name__ == "__main__":
    app()
