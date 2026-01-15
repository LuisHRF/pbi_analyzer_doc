"""Tests para los modelos Pydantic."""

from datetime import datetime

import pytest

from pbi_analyzer.models.schema import (
    ColumnModel,
    ComplexityLevel,
    DataCategory,
    DataType,
    MeasureCategory,
    MeasureModel,
    ModelMetadata,
    RelationshipModel,
    TableModel,
)


def test_column_model_defaults():
    col = ColumnModel(name="TestColumn")
    assert col.name == "TestColumn"
    assert col.data_type == DataType.unknown
    assert col.category == DataCategory.unknown
    assert col.semantic_id != ""


def test_measure_model_semantic_id():
    m1 = MeasureModel(name="Revenue", expression="SUM([Amount])")
    m2 = MeasureModel(name="Revenue", expression="SUM([Amount])")
    m3 = MeasureModel(name="Revenue", expression="SUM([Total])")
    
    assert m1.semantic_id == m2.semantic_id
    assert m1.semantic_id != m3.semantic_id


def test_table_model_with_columns_and_measures():
    table = TableModel(
        name="Sales",
        columns=[
            ColumnModel(name="Date", data_type=DataType.date),
            ColumnModel(name="Amount", data_type=DataType.double),
        ],
        measures=[
            MeasureModel(name="Total", expression="SUM([Amount])"),
        ],
    )
    assert len(table.columns) == 2
    assert len(table.measures) == 1
    assert table.semantic_id != ""


def test_model_metadata_counts():
    metadata = ModelMetadata(
        model_name="TestModel",
        generated_at=datetime.now(),
        tables=[
            TableModel(
                name="Table1",
                columns=[ColumnModel(name="Col1"), ColumnModel(name="Col2")],
                measures=[MeasureModel(name="M1", expression="1")],
            ),
            TableModel(
                name="Table2",
                columns=[ColumnModel(name="Col3")],
            ),
        ],
        relationships=[],
    )
    
    assert metadata.table_count == 2
    assert metadata.column_count == 3
    assert metadata.measure_count == 1
    assert metadata.relationship_count == 0


def test_model_metadata_from_json():
    """Test que ModelMetadata puede reconstruirse desde JSON."""
    data = {
        "model_name": "Test",
        "generated_at": "2025-01-15T10:00:00",
        "locale": "es",
        "tables": [
            {
                "name": "TestTable",
                "columns": [{"name": "Col1"}],
                "measures": [],
            }
        ],
        "relationships": [],
        "summary": {"tables": 1},  # Extra field should be ignored
    }
    
    metadata = ModelMetadata.model_validate(data)
    assert metadata.model_name == "Test"
    assert metadata.table_count == 1
