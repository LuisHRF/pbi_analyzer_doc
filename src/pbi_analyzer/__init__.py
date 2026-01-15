"""
pbi_analyzer - Herramienta para documentar modelos Power BI

Extrae metadatos de archivos .pbit/.pbix y genera:
- Documentación en Markdown
- Contexto AI en JSON/JSONL
- Diferencias entre versiones
"""

__version__ = "0.1.0"
__author__ = "PBI Analyzer Team"

from pbi_analyzer.models.schema import ModelMetadata
from pbi_analyzer.io.extractor import load_model_metadata
from pbi_analyzer.processing.normalize import normalize_model

__all__ = [
    "ModelMetadata",
    "load_model_metadata",
    "normalize_model",
    "__version__",
]
