"""Multi-format dataset parser for uploaded files."""

import io
import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

SUPPORTED_EXTENSIONS = {
    ".csv", ".tsv", ".txt", ".json", ".ndjson", ".jsonl",
    ".xlsx", ".xls", ".parquet", ".pq", ".xml", ".feather",
}


@dataclass
class ParsedDataset:
    dataframe: pd.DataFrame
    format: str
    row_count: int
    column_count: int


def detect_format(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext in SUPPORTED_EXTENSIONS:
        return ext.lstrip(".")
    # Sniff content
    sample = content[:512].decode("utf-8", errors="ignore").strip()
    if sample.startswith("{") or sample.startswith("["):
        return "json"
    if sample.count(",") > sample.count("\t"):
        return "csv"
    if "\t" in sample:
        return "tsv"
    return "csv"


def parse_dataset(filename: str, content: bytes) -> ParsedDataset:
    ext = f".{detect_format(filename, content)}"
    buffer = io.BytesIO(content)

    try:
        if ext in (".csv",):
            df = pd.read_csv(buffer)
        elif ext in (".tsv",):
            df = pd.read_csv(buffer, sep="\t")
        elif ext in (".txt",):
            buffer.seek(0)
            df = pd.read_csv(buffer, sep=None, engine="python")
        elif ext in (".json",):
            df = pd.read_json(buffer)
        elif ext in (".ndjson", ".jsonl"):
            df = pd.read_json(buffer, lines=True)
        elif ext in (".xlsx", ".xls"):
            df = pd.read_excel(buffer)
        elif ext in (".parquet", ".pq"):
            df = pd.read_parquet(buffer)
        elif ext in (".xml",):
            df = pd.read_xml(buffer)
        elif ext in (".feather",):
            df = pd.read_feather(buffer)
        else:
            raise ValueError(f"Unsupported format: {ext}")
    except Exception as exc:
        raise ValueError(f"Could not parse file as {ext.lstrip('.')}: {exc}") from exc

    if df.empty and len(df.columns) == 0:
        raise ValueError("File appears empty or has no readable columns.")

    return ParsedDataset(
        dataframe=df,
        format=ext.lstrip("."),
        row_count=len(df),
        column_count=len(df.columns),
    )


def compute_column_stats(df: pd.DataFrame) -> dict[str, dict]:
    stats: dict[str, dict] = {}
    for col in df.columns:
        series = df[col]
        null_pct = round(float(series.isna().mean()), 4)
        dtype = str(series.dtype)
        stats[str(col)] = {
            "null_percentage": null_pct,
            "unique_count": int(series.nunique(dropna=True)),
            "sample_values": [str(v) for v in series.dropna().head(3).tolist()],
        }
    return stats


def map_pandas_dtype(dtype: str) -> str:
    if "int" in dtype:
        return "integer"
    if "float" in dtype:
        return "float"
    if "datetime" in dtype:
        return "timestamp"
    if "bool" in dtype:
        return "boolean"
    return "varchar"
