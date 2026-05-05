from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from etl_common import CLEAN_DIR


CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS dim_sector (
    sector_id INTEGER PRIMARY KEY,
    sector_name TEXT UNIQUE NOT NULL,
    sector_code TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS dim_company (
    symbol VARCHAR(20) PRIMARY KEY,
    company_name TEXT NOT NULL,
    sector_id INTEGER REFERENCES dim_sector(sector_id),
    sector_name TEXT,
    sub_sector TEXT,
    company_logo TEXT,
    chart_link TEXT,
    website TEXT,
    nse_url TEXT,
    bse_url TEXT,
    face_value NUMERIC,
    book_value NUMERIC,
    roce_percentage NUMERIC,
    roe_percentage NUMERIC,
    about_company TEXT
);

CREATE TABLE IF NOT EXISTS dim_year (
    year_id INTEGER PRIMARY KEY,
    year_label TEXT NOT NULL,
    fiscal_year INTEGER,
    quarter TEXT,
    is_ttm BOOLEAN DEFAULT FALSE,
    is_half_year BOOLEAN DEFAULT FALSE,
    sort_order INTEGER
);

CREATE TABLE IF NOT EXISTS dim_health_label (
    label_id INTEGER PRIMARY KEY,
    label_name TEXT UNIQUE NOT NULL,
    min_score NUMERIC NOT NULL,
    max_score NUMERIC NOT NULL,
    color_hex TEXT
);

CREATE TABLE IF NOT EXISTS fact_profit_loss (
    symbol VARCHAR(20) REFERENCES dim_company(symbol),
    year_id INTEGER REFERENCES dim_year(year_id),
    sales NUMERIC,
    expenses NUMERIC,
    operating_profit NUMERIC,
    opm_pct NUMERIC,
    other_income NUMERIC,
    interest NUMERIC,
    depreciation NUMERIC,
    profit_before_tax NUMERIC,
    tax_pct NUMERIC,
    net_profit NUMERIC,
    eps NUMERIC,
    dividend_payout_pct NUMERIC,
    net_profit_margin_pct NUMERIC,
    expense_ratio_pct NUMERIC,
    interest_coverage NUMERIC,
    asset_turnover NUMERIC,
    return_on_assets NUMERIC,
    PRIMARY KEY (symbol, year_id)
);

CREATE TABLE IF NOT EXISTS fact_balance_sheet (
    symbol VARCHAR(20) REFERENCES dim_company(symbol),
    year_id INTEGER REFERENCES dim_year(year_id),
    equity_capital NUMERIC,
    reserves NUMERIC,
    borrowings NUMERIC,
    other_liabilities NUMERIC,
    total_liabilities NUMERIC,
    fixed_assets NUMERIC,
    cwip NUMERIC,
    investments NUMERIC,
    other_assets NUMERIC,
    total_assets NUMERIC,
    debt_to_equity NUMERIC,
    equity_ratio NUMERIC,
    book_value_per_share NUMERIC,
    PRIMARY KEY (symbol, year_id)
);

CREATE TABLE IF NOT EXISTS fact_cash_flow (
    symbol VARCHAR(20) REFERENCES dim_company(symbol),
    year_id INTEGER REFERENCES dim_year(year_id),
    operating_activity NUMERIC,
    investing_activity NUMERIC,
    financing_activity NUMERIC,
    net_cash_flow NUMERIC,
    free_cash_flow NUMERIC,
    cash_conversion_ratio NUMERIC,
    PRIMARY KEY (symbol, year_id)
);

CREATE TABLE IF NOT EXISTS fact_analysis (
    symbol VARCHAR(20) REFERENCES dim_company(symbol),
    period_label TEXT,
    compounded_sales_growth_pct NUMERIC,
    compounded_profit_growth_pct NUMERIC,
    stock_price_cagr_pct NUMERIC,
    roe_pct NUMERIC,
    PRIMARY KEY (symbol, period_label)
);

CREATE TABLE IF NOT EXISTS fact_ml_scores (
    symbol VARCHAR(20) REFERENCES dim_company(symbol),
    computed_at TIMESTAMPTZ,
    overall_score NUMERIC,
    profitability_score NUMERIC,
    growth_score NUMERIC,
    leverage_score NUMERIC,
    cashflow_score NUMERIC,
    dividend_score NUMERIC,
    trend_score NUMERIC,
    health_label TEXT,
    PRIMARY KEY (symbol, computed_at)
);

CREATE TABLE IF NOT EXISTS fact_pros_cons (
    insight_id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) REFERENCES dim_company(symbol),
    is_pro BOOLEAN NOT NULL,
    category TEXT,
    text TEXT NOT NULL,
    source TEXT,
    confidence NUMERIC,
    generated_at TIMESTAMPTZ,
    UNIQUE (symbol, is_pro, text)
);

CREATE TABLE IF NOT EXISTS fact_documents (
    symbol VARCHAR(20) REFERENCES dim_company(symbol),
    year_id INTEGER REFERENCES dim_year(year_id),
    annual_report_url TEXT,
    PRIMARY KEY (symbol, year_id)
);
"""


TABLE_ORDER = [
    "dim_sector",
    "dim_year",
    "dim_health_label",
    "dim_company",
    "fact_profit_loss",
    "fact_balance_sheet",
    "fact_cash_flow",
    "fact_analysis",
    "fact_ml_scores",
    "fact_pros_cons",
    "fact_documents",
]

KEYS = {
    "dim_sector": ["sector_id"],
    "dim_year": ["year_id"],
    "dim_health_label": ["label_id"],
    "dim_company": ["symbol"],
    "fact_profit_loss": ["symbol", "year_id"],
    "fact_balance_sheet": ["symbol", "year_id"],
    "fact_cash_flow": ["symbol", "year_id"],
    "fact_analysis": ["symbol", "period_label"],
    "fact_ml_scores": ["symbol", "computed_at"],
    "fact_pros_cons": ["symbol", "is_pro", "text"],
    "fact_documents": ["symbol", "year_id"],
}


def read_clean_table(name: str) -> pd.DataFrame:
    path = CLEAN_DIR / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing clean dataset: {path}")
    return pd.read_csv(path)


def count_rows(connection, table: str) -> int:
    return connection.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()


def upsert_dataframe(connection, table: str, frame: pd.DataFrame, keys: list[str]) -> None:
    if frame.empty:
        print(f"{table}: no rows to load")
        return
    temp_table = f"_staging_{table}"
    frame = frame.where(pd.notna(frame), None)
    frame.to_sql(temp_table, connection, if_exists="replace", index=False)
    columns = list(frame.columns)
    quoted_columns = ", ".join(f'"{column}"' for column in columns)
    select_columns = ", ".join(f'"{column}"' for column in columns)
    conflict_columns = ", ".join(f'"{column}"' for column in keys)
    update_columns = [column for column in columns if column not in keys]
    if update_columns:
        updates = ", ".join(f'"{column}" = EXCLUDED."{column}"' for column in update_columns)
        conflict_action = f"DO UPDATE SET {updates}"
    else:
        conflict_action = "DO NOTHING"
    connection.execute(
        text(
            f"""
            INSERT INTO {table} ({quoted_columns})
            SELECT {select_columns} FROM {temp_table}
            ON CONFLICT ({conflict_columns}) {conflict_action}
            """
        )
    )
    connection.execute(text(f"DROP TABLE {temp_table}"))


def quality_checks(connection) -> None:
    checks = {
        "companies_without_sector": "SELECT COUNT(*) FROM dim_company WHERE sector_id IS NULL",
        "profit_loss_without_company": "SELECT COUNT(*) FROM fact_profit_loss f LEFT JOIN dim_company d ON f.symbol = d.symbol WHERE d.symbol IS NULL",
        "balance_sheet_without_year": "SELECT COUNT(*) FROM fact_balance_sheet f LEFT JOIN dim_year d ON f.year_id = d.year_id WHERE d.year_id IS NULL",
        "negative_total_assets": "SELECT COUNT(*) FROM fact_balance_sheet WHERE total_assets < 0",
    }
    print("Data quality checks:")
    for name, sql in checks.items():
        print(f"  {name}: {connection.execute(text(sql)).scalar_one()}")


def main() -> None:
    database_url = os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/nifty100")
    engine = create_engine(database_url, future=True)
    with engine.begin() as connection:
        connection.execute(text(CREATE_TABLES_SQL))
        for table in TABLE_ORDER:
            before = count_rows(connection, table)
            frame = read_clean_table(table)
            upsert_dataframe(connection, table, frame, KEYS[table])
            after = count_rows(connection, table)
            print(f"{table}: before={before:,}, source={len(frame):,}, after={after:,}")
        quality_checks(connection)


if __name__ == "__main__":
    main()
