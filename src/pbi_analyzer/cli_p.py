from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Optional

import structlog
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import Settings, get_settings
from .logging import configure_logging
from .io.extractor import load_model_metadata, DataModelExtractionError
from .io.resolver import glob_inputs, ensure_output_dir
from .processing.normalize import normalize_model
from .processing.diff import diff_models
from .exporters.json_exporter import export_json, metadata_to_dict
from .exporters.jsonl_exporter import export_jsonl
from .exporters.markdown_exporter import export_markdown
from .utils.paths import build_output_path

app = typer.Typer(
    name="pbi-analyzer",
    add_completion=False,
    no_args_is_help=True,
    help="Herramienta para documentar modelos Power BI (.pbit/.pbix)",
)
console = Console()
logger = structlog.get_logger()


@app.callback()
def main(
    ctx: typer.Context,
    config_file: Optional[Path] = typer.Option(
        None, "--config", "-c", help="Ruta a archivo .env para override de configuración"
    ),
    log_level: Optional[str] = typer.Option(
        None, "--log-level", help="Override del nivel de log (DEBUG/INFO/WARNING/ERROR)"
    ),
    log_format: Optional[str] = typer.Option(
        None, "--log-format", help="Formato de log: console|json"
    ),
) -> None:
    settings = get_settings()

    if config_file:
        settings = Settings(_env_file=config_file, _env_file_encoding="utf-8")
    if log_level:
        settings.log_level = log_level.upper()
    if log_format:
        settings.log_format = log_format

    configure_logging(settings)
    ctx.obj = {"settings": settings}


def _process_single_file(
    input_path: Path,
    output_dir: Path,
    locale: str,
) -> dict:
    result = {"input": str(input_path), "success": False, "outputs": []}

    try:
        metadata = load_model_metadata(input_path, locale=locale)
        metadata = normalize_model(metadata)
        out_path = build_output_path(output_dir, input_path.stem)
        
        md_file = out_path / "model_documentation.md"
        json_file = out_path / "metadata.json"
        jsonl_file = out_path / "model_context.jsonl"
        
        export_markdown(metadata, md_file, locale)
        export_json(metadata, json_file)
        export_jsonl(metadata, jsonl_file)
        
        result["success"] = True
        result["outputs"] = [str(md_file), str(json_file), str(jsonl_file)]
        result["summary"] = {
            "tables": metadata.table_count,
            "columns": metadata.column_count,
            "measures": metadata.measure_count,
            "relationships": metadata.relationship_count,
        }
        
    except DataModelExtractionError as e:
        result["error"] = f"Error extrayendo modelo: {e}"
    except Exception as e:
        result["error"] = f"Error inesperado: {e}"
    
    return result


@app.command()
def generate(
    ctx: typer.Context,
    input: Path = typer.Argument(
        ...,
        help="Archivo .pbit/.pbix a procesar",
        exists=True,
    ),
    output: Optional[Path] = typer.Option(
        None, "--out", "-o", help="Directorio de salida"
    ),
    lang: Optional[str] = typer.Option(
        None, "--lang", "-l", help="Idioma de documentación: es|en"
    ),
) -> None:
    settings: Settings = ctx.obj["settings"]
    out_dir = output or settings.output_dir
    locale = lang or settings.default_language

    ensure_output_dir(out_dir)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(f"Procesando {input.name}...", total=None)
        result = _process_single_file(input, out_dir, locale)
        progress.update(task, completed=True)

    if result["success"]:
        console.print(f"\n[green]✓[/green] Documentación generada para [bold]{input.name}[/bold]")
        console.print(f"  Tablas: {result['summary']['tables']}")
        console.print(f"  Columnas: {result['summary']['columns']}")
        console.print(f"  Medidas: {result['summary']['measures']}")
        console.print(f"  Relaciones: {result['summary']['relationships']}")
        console.print("\nArchivos generados:")
        for out_file in result["outputs"]:
            console.print(f"  • {out_file}")
    else:
        console.print(f"\n[red]✗[/red] Error procesando {input.name}")
        console.print(f"  {result.get('error', 'Error desconocido')}")
        raise typer.Exit(code=1)


@app.command()
def batch(
    ctx: typer.Context,
    input_glob: str = typer.Argument(
        ...,
        help="Patrón glob para archivos .pbit/.pbix (ej: data/*.pbit)",
    ),
    output: Optional[Path] = typer.Option(
        None, "--out", "-o", help="Directorio de salida"
    ),
    workers: Optional[int] = typer.Option(
        None, "--workers", "-w", help="Número de workers paralelos"
    ),
    lang: Optional[str] = typer.Option(
        None, "--lang", "-l", help="Idioma de documentación: es|en"
    ),
) -> None:
    settings: Settings = ctx.obj["settings"]
    out_dir = output or settings.output_dir
    pool_size = workers or settings.workers
    locale = lang or settings.default_language

    ensure_output_dir(out_dir)

    files = glob_inputs(input_glob)
    if not files:
        console.print(f"[yellow]⚠[/yellow] No se encontraron archivos con el patrón: {input_glob}")
        raise typer.Exit(code=1)

    console.print(f"Encontrados {len(files)} archivo(s) para procesar\n")

    results: List[dict] = []
    success_count = 0
    error_count = 0

    with Progress(console=console) as progress:
        task = progress.add_task("Procesando archivos...", total=len(files))

        with ThreadPoolExecutor(max_workers=pool_size) as executor:
            futures = {
                executor.submit(_process_single_file, f, out_dir, locale): f
                for f in files
            }

            for future in as_completed(futures):
                file_path = futures[future]
                result = future.result()
                results.append(result)

                if result["success"]:
                    success_count += 1
                    console.print(f"[green]✓[/green] {file_path.name}")
                else:
                    error_count += 1
                    console.print(f"[red]✗[/red] {file_path.name}: {result.get('error', 'Error')}")

                progress.advance(task)

    console.print(f"\n[bold]Resumen:[/bold]")
    console.print(f"  Exitosos: {success_count}")
    console.print(f"  Errores: {error_count}")

    if error_count > 0:
        raise typer.Exit(code=1)


@app.command()
def diff(
    ctx: typer.Context,
    old: Path = typer.Argument(
        ...,
        help="metadata.json de versión anterior",
        exists=True,
    ),
    new: Path = typer.Argument(
        ...,
        help="metadata.json de versión nueva",
        exists=True,
    ),
    output: Optional[Path] = typer.Option(
        None, "--out", "-o", help="Archivo de salida (diff.json o diff.md)"
    ),
) -> None:
    from .models.schema import ModelMetadata
    
    try:
        old_data = json.loads(old.read_text(encoding="utf-8"))
        new_data = json.loads(new.read_text(encoding="utf-8"))
        
        old_metadata = ModelMetadata.model_validate(old_data)
        new_metadata = ModelMetadata.model_validate(new_data)
        
        differences = diff_models(old_metadata, new_metadata)
        total_changes = sum(len(v) for v in differences.values() if isinstance(v, list))
        
        if output:
            if output.suffix == ".json":
                output.write_text(json.dumps(differences, indent=2), encoding="utf-8")
            else:
                md_lines = ["# Diferencias entre versiones\n"]
                for key, items in differences.items():
                    if items:
                        md_lines.append(f"## {key.replace('_', ' ').title()}\n")
                        for item in items:
                            md_lines.append(f"- {item}\n")
                output.write_text("\n".join(md_lines), encoding="utf-8")
            
            console.print(f"[green]✓[/green] Diff guardado en {output}")
        else:
            console.print_json(data=differences)
        
        console.print(f"\n[bold]Total de cambios detectados:[/bold] {total_changes}")
        
    except Exception as e:
        console.print(f"[red]✗[/red] Error comparando versiones: {e}")
        raise typer.Exit(code=1)


@app.command()
def inspect(
    ctx: typer.Context,
    input: Path = typer.Argument(
        ...,
        help="Archivo .pbit/.pbix para inspección",
        exists=True,
    ),
    section: str = typer.Option(
        "summary",
        "--section", "-s",
        help="Sección a inspeccionar: summary|tables|measures|relationships|schema",
    ),
) -> None:
    settings: Settings = ctx.obj["settings"]
    
    try:
        metadata = load_model_metadata(input, locale=settings.default_language)
        metadata = normalize_model(metadata)
        
        if section == "summary":
            console.print(f"\n[bold]{metadata.model_name}[/bold]")
            console.print(f"  Tablas: {metadata.table_count}")
            console.print(f"  Columnas: {metadata.column_count}")
            console.print(f"  Medidas: {metadata.measure_count}")
            console.print(f"  Relaciones: {metadata.relationship_count}")
            
        elif section == "tables":
            console.print("\n[bold]Tablas:[/bold]")
            for t in metadata.tables:
                hidden = " (oculta)" if t.is_hidden else ""
                console.print(f"  • {t.name}{hidden} - {len(t.columns)} cols, {len(t.measures)} medidas")
                
        elif section == "measures":
            console.print("\n[bold]Medidas:[/bold]")
            for t in metadata.tables:
                if t.measures:
                    console.print(f"\n[dim]{t.name}:[/dim]")
                    for m in t.measures:
                        console.print(f"  • {m.name} [{m.category.value}|{m.complexity.value}]")
                        
        elif section == "relationships":
            console.print("\n[bold]Relaciones:[/bold]")
            for r in metadata.relationships:
                active = "✓" if r.is_active else "✗"
                console.print(f"  {active} {r.from_table}.{r.from_column} → {r.to_table}.{r.to_column}")
                
        elif section == "schema":
            data = metadata_to_dict(metadata)
            console.print_json(data=data)
            
        else:
            console.print(f"[yellow]⚠[/yellow] Sección desconocida: {section}")
            console.print("  Opciones: summary, tables, measures, relationships, schema")
            
    except Exception as e:
        console.print(f"[red]✗[/red] Error inspeccionando archivo: {e}")
        raise typer.Exit(code=1)


@app.command()
def validate(
    ctx: typer.Context,
    metadata: Path = typer.Argument(
        ...,
        help="Archivo metadata.json a validar",
        exists=True,
    ),
) -> None:
    from .models.schema import ModelMetadata
    
    try:
        data = json.loads(metadata.read_text(encoding="utf-8"))
        validated = ModelMetadata.model_validate(data)
        
        console.print(f"[green]✓[/green] metadata.json válido")
        console.print(f"  Modelo: {validated.model_name}")
        console.print(f"  Tablas: {validated.table_count}")
        console.print(f"  Medidas: {validated.measure_count}")
        
    except Exception as e:
        console.print(f"[red]✗[/red] metadata.json inválido: {e}")
        raise typer.Exit(code=1)


def run() -> None:
    app()


if __name__ == "__main__":
    run()
