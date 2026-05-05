from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import pandas as pd

from etl_common import PROJECT_ROOT, RAW_DIR, SOURCE_TABLES, clean_nulls, ensure_dirs, write_csv


INSERT_RE = re.compile(
    r"INSERT\s+INTO\s+`?(?P<table>\w+)`?\s*(?:\((?P<columns>.*?)\))?\s*VALUES\s*(?P<values>.*?);",
    re.IGNORECASE | re.DOTALL,
)


EXCEL_EXPORTS = {
    "companies": "companies (1).xlsx",
    "analysis": "analysis (1).xlsx",
    "balancesheet": "balancesheet (1).xlsx",
    "profitandloss": "profitandloss (1).xlsx",
    "cashflow": "cashflow (1).xlsx",
    "prosandcons": "prosandcons (1).xlsx",
    "documents": "documents (1).xlsx",
}


def split_sql_tuples(values_sql: str) -> list[str]:
    tuples = []
    depth = 0
    in_string = False
    escape = False
    start = None
    quote_char = ""

    for index, char in enumerate(values_sql):
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == quote_char:
                in_string = False
            continue

        if char in {"'", '"'}:
            in_string = True
            quote_char = char
        elif char == "(":
            if depth == 0:
                start = index + 1
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0 and start is not None:
                tuples.append(values_sql[start:index])
                start = None
    return tuples


def parse_tuple(tuple_sql: str) -> list[object]:
    reader = csv.reader(
        [tuple_sql],
        delimiter=",",
        quotechar="'",
        escapechar="\\",
        doublequote=False,
        skipinitialspace=True,
    )
    values = next(reader)
    cleaned = []
    for value in values:
        value = value.strip()
        if value.upper() == "NULL":
            cleaned.append(pd.NA)
        else:
            cleaned.append(value)
    return cleaned


def parse_column_list(columns_sql: str | None, row_width: int) -> list[str]:
    if columns_sql:
        return [column.strip().strip("`") for column in columns_sql.split(",")]
    return [f"column_{index + 1}" for index in range(row_width)]


def extract_sql_dump(sql_path: Path, output_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    sql_text = sql_path.read_text(encoding="utf-8", errors="replace")
    extracted: dict[str, list[list[object]]] = {table: [] for table in SOURCE_TABLES}
    columns_by_table: dict[str, list[str]] = {}

    for match in INSERT_RE.finditer(sql_text):
        table = match.group("table")
        if table not in extracted:
            continue
        tuple_sqls = split_sql_tuples(match.group("values"))
        rows = [parse_tuple(tuple_sql) for tuple_sql in tuple_sqls]
        if not rows:
            continue
        columns_by_table.setdefault(table, parse_column_list(match.group("columns"), len(rows[0])))
        extracted[table].extend(rows)

    frames: dict[str, pd.DataFrame] = {}
    for table in SOURCE_TABLES:
        rows = extracted[table]
        columns = columns_by_table.get(table)
        if not rows:
            print(f"No rows found for {table}")
            continue
        frame = clean_nulls(pd.DataFrame(rows, columns=columns))
        frames[table] = frame
        write_csv(frame, output_dir / f"{table}.csv")
        print(f"{table}: {len(frame):,} rows, columns={list(frame.columns)}")
    return frames


def read_excel_export(path: Path) -> pd.DataFrame:
    frame = pd.read_excel(path, dtype=str)
    if frame.empty:
        return frame
    header = [str(value).strip() for value in frame.iloc[0].tolist()]
    frame = frame.iloc[1:].reset_index(drop=True)
    frame.columns = [column.strip().lower() for column in header]
    return clean_nulls(frame.dropna(how="all"))


def extract_excel_exports(excel_dir: Path, output_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    for table, filename in EXCEL_EXPORTS.items():
        path = excel_dir / filename
        if not path.exists():
            print(f"Skipping missing Excel export for {table}: {path}")
            continue
        frame = read_excel_export(path)
        frames[table] = frame
        write_csv(frame, output_dir / f"{table}.csv")
        print(f"{table}: {len(frame):,} rows, columns={list(frame.columns)}")
    return frames


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract Nifty 100 raw tables from a MariaDB/MySQL SQL dump or Excel export folder.")
    parser.add_argument(
        "source",
        nargs="?",
        default=str(PROJECT_ROOT / "scriptticker.sql"),
        help="Path to the source SQL dump or folder containing downloaded Excel exports. Defaults to ./scriptticker.sql.",
    )
    args = parser.parse_args()
    ensure_dirs()
    source_path = Path(args.source)
    if source_path.is_dir():
        extract_excel_exports(source_path)
    elif source_path.exists():
        extract_sql_dump(source_path)
    else:
        raise FileNotFoundError(f"Source SQL dump or Excel export folder not found: {source_path}")


if __name__ == "__main__":
    main()
