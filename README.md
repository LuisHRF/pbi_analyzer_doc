# pbi-analyzer

**Herramienta profesional para documentar modelos Power BI**

Extrae metadatos de archivos `.pbit` y `.pbix` exportados, generando:
- Documentación en Markdown con formato DAX jerárquico
- Contexto AI en JSON/JSONL listo para embeddings
- Diferencias entre versiones de modelos
- Validación de schemas
- Normalización de categorías y complejidad de medidas para priorizar revisiones
- Agrupación de medidas por categorías de negocio (ingresos, costos, KPIs, etc.)

## Requisitos

- Python 3.10+ (probado en 3.10 y 3.11)
- Power BI Desktop para exportar el modelo (`Archivo` → `Exportar` → `.pbit/.pbix`)
- Sistema operativo: Windows o Linux (solo lectura del ZIP de Power BI)

## Características clave

- CLI basada en Typer con comandos `generate`, `batch`, `diff`, `inspect` y `validate`.
- Exportadores a Markdown, JSON y JSONL listos para pipelines de embeddings.
- Normalización automática: categoriza columnas, asigna categorías a medidas y estima complejidad DAX.
- Multiidioma (es/en) para documentación y etiquetas de tablas/medidas.

## Instalación

```bash
# Desde el repositorio
pip install -e .

# O directamente con dependencias de desarrollo
pip install -e ".[dev]"
```

## Uso rápido

### Generar documentación

```bash
# Un solo archivo
pbi-analyzer generate mi-modelo.pbit --out output/

# Múltiples archivos
pbi-analyzer batch "data/*.pbit" --out output/ --workers 4

# En español (default) o inglés
pbi-analyzer generate modelo.pbit --lang en
```

### Inspeccionar modelo

```bash
# Resumen rápido
pbi-analyzer inspect modelo.pbit

# Ver medidas
pbi-analyzer inspect modelo.pbit --section measures

# Ver relaciones
pbi-analyzer inspect modelo.pbit --section relationships

# Schema completo en JSON
pbi-analyzer inspect modelo.pbit --section schema
```

### Comparar versiones

```bash
pbi-analyzer diff output/v1/metadata.json output/v2/metadata.json --out diff.md
```

### Validar metadata

```bash
pbi-analyzer validate output/metadata.json
```

### Flujo completo (ejemplo)

```bash
# 1) Documentar el modelo y generar salidas
pbi-analyzer generate data/modelo.pbit --out output/modelo_v1

# 2) Inspeccionar medidas con categorías y complejidad
pbi-analyzer inspect data/modelo.pbit --section measures

# 3) Repetir tras cambios y comparar versiones
pbi-analyzer generate data/modelo_mod.pbit --out output/modelo_v2
pbi-analyzer diff output/modelo_v1/metadata.json output/modelo_v2/metadata.json --out diff.md
```

## Archivos generados

| Archivo | Descripción |
|---------|-------------|
| `model_documentation.md` | Documentación legible con tablas, medidas y relaciones, con DAX formateado |
| `metadata.json` | Metadata completa del modelo en JSON (tablas, columnas, medidas, relaciones, categorías) |
| `model_context.jsonl` | Líneas de contexto para AI/embeddings (una por medida/columna/relación) |

Notas:
- La carpeta de salida se nombra a partir del archivo de entrada (`{stem}/`).
- El idioma de la documentación se controla con `--lang` o `PBI_DEFAULT_LANGUAGE`.

## Estructura del proyecto

```
src/pbi_analyzer/
├── cli_p.py          # CLI principal (Typer)
├── config.py         # Configuración (pydantic-settings)
├── logging.py        # Logging estructurado (structlog)
├── models/           # Modelos Pydantic
│   ├── schema.py     # Tablas, columnas, medidas, relaciones
│   └── context.py    # Líneas de contexto AI
├── io/               # Entrada/salida
│   ├── decoder.py    # Decodificación de DataModelSchema
│   ├── extractor.py  # Extracción de .pbit/.pbix
│   └── resolver.py   # Resolución de paths y globs
├── processing/       # Procesamiento
│   ├── normalize.py  # Normalización y categorización
│   ├── categorize.py # Categorización de medidas
│   ├── dax_format.py # Formateo DAX jerárquico
│   └── diff.py       # Comparación de modelos
├── exporters/        # Exportadores
│   ├── markdown_exporter.py
│   ├── json_exporter.py
│   └── jsonl_exporter.py
└── utils/            # Utilidades
    ├── hashing.py
    ├── paths.py
    └── timing.py
```

## Configuración

Crea un archivo `.env` en el directorio raíz:

```env
PBI_DEFAULT_LANGUAGE=es
PBI_OUTPUT_DIR=output
PBI_WORKERS=4
PBI_LOG_LEVEL=INFO
PBI_LOG_FORMAT=console
```

O usa flags en la CLI:

```bash
pbi-analyzer --log-level DEBUG generate modelo.pbit
```

## Desarrollo

```bash
# Instalar dependencias de desarrollo
pip install -e ".[dev]"

# Ejecutar tests
pytest

# Lint y formato
ruff check src/
black src/

# Type checking
mypy src/
```

## Licencia

MIT
