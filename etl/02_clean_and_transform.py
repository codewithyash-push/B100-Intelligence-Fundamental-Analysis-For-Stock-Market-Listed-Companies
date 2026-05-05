from __future__ import annotations

import pandas as pd

from etl_common import (
    CLEAN_DIR,
    RAW_DIR,
    SECTOR_DESCRIPTIONS,
    SECTOR_MAPPING_PATH,
    SECTOR_OVERRIDES,
    SOURCE_TABLES,
    add_year_columns,
    clean_nulls,
    clean_text,
    ensure_dirs,
    make_dim_year,
    normalize_numeric_columns,
    normalize_symbol,
    parse_analysis_metric,
    safe_divide,
    write_csv,
)


def load_raw() -> dict[str, pd.DataFrame]:
    frames = {}
    for table in SOURCE_TABLES:
        path = RAW_DIR / f"{table}.csv"
        if path.exists():
            frame = clean_nulls(pd.read_csv(path, dtype=str))
            frame.columns = [column.strip().lower() for column in frame.columns]
            frames[table] = frame
        else:
            print(f"Skipping missing raw file: {path}")
    return frames


def build_sector_mapping(symbols) -> pd.DataFrame:
    rows = []
    for symbol in sorted({normalize_symbol(symbol) for symbol in symbols if pd.notna(symbol)}):
        sector_name, sub_sector = SECTOR_OVERRIDES.get(symbol, ("Unclassified", "Manual Review Required"))
        rows.append({"symbol": symbol, "sector_name": sector_name, "sub_sector": sub_sector})
    mapping = pd.DataFrame(rows)
    write_csv(mapping, SECTOR_MAPPING_PATH)
    return mapping


def build_dim_sector(mapping: pd.DataFrame) -> pd.DataFrame:
    sectors = sorted(mapping["sector_name"].dropna().unique())
    return pd.DataFrame(
        [
            {
                "sector_id": index + 1,
                "sector_name": sector,
                "sector_code": "".join(word[0] for word in sector.replace("&", " ").split()).upper(),
                "description": SECTOR_DESCRIPTIONS.get(sector, f"{sector} companies."),
            }
            for index, sector in enumerate(sectors)
        ]
    )


def build_dim_company(companies: pd.DataFrame, mapping: pd.DataFrame, sectors: pd.DataFrame, symbols) -> pd.DataFrame:
    companies = companies.copy()
    companies["id"] = companies["id"].apply(normalize_symbol)
    known_symbols = set(companies["id"].dropna())
    supplemental_rows = []
    for symbol in sorted({normalize_symbol(symbol) for symbol in symbols if pd.notna(symbol)} - known_symbols):
        supplemental_rows.append(
            {
                "id": symbol,
                "company_logo": pd.NA,
                "company_name": symbol,
                "chart_link": pd.NA,
                "about_company": pd.NA,
                "website": pd.NA,
                "nse_profile": pd.NA,
                "bse_profile": pd.NA,
                "face_value": pd.NA,
                "book_value": pd.NA,
                "roce_percentage": pd.NA,
                "roe_percentage": pd.NA,
            }
        )
    if supplemental_rows:
        companies = pd.concat([companies, pd.DataFrame(supplemental_rows)], ignore_index=True)
    companies["company_name"] = companies["company_name"].apply(clean_text)
    companies["about_company"] = companies["about_company"].apply(clean_text)
    companies = normalize_numeric_columns(
        companies,
        skip={"id", "company_logo", "company_name", "chart_link", "about_company", "website", "nse_profile", "bse_profile"},
    )
    merged = companies.merge(mapping, left_on="id", right_on="symbol", how="left")
    merged = merged.drop(columns=["symbol"])
    merged = merged.merge(sectors[["sector_id", "sector_name"]], on="sector_name", how="left")
    return merged.rename(
        columns={
            "id": "symbol",
            "nse_profile": "nse_url",
            "bse_profile": "bse_url",
        }
    )[
        [
            "symbol",
            "company_name",
            "sector_id",
            "sector_name",
            "sub_sector",
            "company_logo",
            "chart_link",
            "website",
            "nse_url",
            "bse_url",
            "face_value",
            "book_value",
            "roce_percentage",
            "roe_percentage",
            "about_company",
        ]
    ]


def transform_profit_loss(raw: pd.DataFrame, balance_sheet: pd.DataFrame) -> pd.DataFrame:
    frame = add_year_columns(raw.copy())
    frame = frame.rename(columns={"company_id": "symbol", "opm_percentage": "opm_pct", "tax_percentage": "tax_pct", "dividend_payout": "dividend_payout_pct"})
    frame["symbol"] = frame["symbol"].apply(normalize_symbol)
    frame = normalize_numeric_columns(frame, skip={"id", "symbol", "year_label", "quarter"})

    frame["net_profit_margin_pct"] = frame.apply(lambda row: safe_divide(row["net_profit"], row["sales"]) * 100 if pd.notna(safe_divide(row["net_profit"], row["sales"])) else pd.NA, axis=1)
    frame["expense_ratio_pct"] = frame.apply(lambda row: safe_divide(row["expenses"], row["sales"]) * 100 if pd.notna(safe_divide(row["expenses"], row["sales"])) else pd.NA, axis=1)
    frame["interest_coverage"] = frame.apply(lambda row: safe_divide(row["operating_profit"], row["interest"]), axis=1)

    totals = balance_sheet[["symbol", "year_id", "total_assets"]].drop_duplicates(["symbol", "year_id"], keep="last").copy()
    frame = frame.merge(totals, on=["symbol", "year_id"], how="left")
    frame["asset_turnover"] = frame.apply(lambda row: safe_divide(row["sales"], row["total_assets"]), axis=1)
    frame["return_on_assets"] = frame.apply(lambda row: safe_divide(row["net_profit"], row["total_assets"]) * 100 if pd.notna(safe_divide(row["net_profit"], row["total_assets"])) else pd.NA, axis=1)
    return frame[
        [
            "symbol",
            "year_id",
            "sales",
            "expenses",
            "operating_profit",
            "opm_pct",
            "other_income",
            "interest",
            "depreciation",
            "profit_before_tax",
            "tax_pct",
            "net_profit",
            "eps",
            "dividend_payout_pct",
            "net_profit_margin_pct",
            "expense_ratio_pct",
            "interest_coverage",
            "asset_turnover",
            "return_on_assets",
        ]
    ].drop_duplicates(["symbol", "year_id"], keep="last").reset_index(drop=True)


def transform_balance_sheet(raw: pd.DataFrame) -> pd.DataFrame:
    frame = add_year_columns(raw.copy())
    frame = frame.rename(columns={"company_id": "symbol", "other_asset": "other_assets"})
    frame["symbol"] = frame["symbol"].apply(normalize_symbol)
    frame = normalize_numeric_columns(frame, skip={"id", "symbol", "year_label", "quarter"})
    equity = frame["equity_capital"] + frame["reserves"]
    frame["debt_to_equity"] = [safe_divide(borrowings, capital) for borrowings, capital in zip(frame["borrowings"], equity)]
    frame["equity_ratio"] = [safe_divide(capital, assets) for capital, assets in zip(equity, frame["total_assets"])]
    frame["book_value_per_share"] = [safe_divide(capital, shares) for capital, shares in zip(equity, frame["equity_capital"])]
    return frame[
        [
            "symbol",
            "year_id",
            "equity_capital",
            "reserves",
            "borrowings",
            "other_liabilities",
            "total_liabilities",
            "fixed_assets",
            "cwip",
            "investments",
            "other_assets",
            "total_assets",
            "debt_to_equity",
            "equity_ratio",
            "book_value_per_share",
        ]
    ].drop_duplicates(["symbol", "year_id"], keep="last").reset_index(drop=True)


def transform_cash_flow(raw: pd.DataFrame, profit_loss: pd.DataFrame) -> pd.DataFrame:
    frame = add_year_columns(raw.copy())
    frame = frame.rename(columns={"company_id": "symbol"})
    frame["symbol"] = frame["symbol"].apply(normalize_symbol)
    frame = normalize_numeric_columns(frame, skip={"id", "symbol", "year_label", "quarter"})
    frame["free_cash_flow"] = frame["operating_activity"] + frame["investing_activity"]
    pl_lookup = profit_loss[["symbol", "year_id", "net_profit"]].drop_duplicates(["symbol", "year_id"], keep="last")
    frame = frame.merge(pl_lookup, on=["symbol", "year_id"], how="left")
    frame["cash_conversion_ratio"] = frame.apply(lambda row: safe_divide(row["operating_activity"], row["net_profit"]), axis=1)
    return frame[["symbol", "year_id", "operating_activity", "investing_activity", "financing_activity", "net_cash_flow", "free_cash_flow", "cash_conversion_ratio"]].drop_duplicates(["symbol", "year_id"], keep="last").reset_index(drop=True)


def transform_analysis(raw: pd.DataFrame) -> pd.DataFrame:
    records = []
    metrics = {
        "compounded_sales_growth": "compounded_sales_growth_pct",
        "compounded_profit_growth": "compounded_profit_growth_pct",
        "stock_price_cagr": "stock_price_cagr_pct",
        "roe": "roe_pct",
    }
    for _, row in raw.iterrows():
        values_by_period = {}
        for source, target in metrics.items():
            period, value = parse_analysis_metric(row.get(source))
            if period:
                values_by_period.setdefault(period, {"symbol": normalize_symbol(row["company_id"]), "period_label": period})
                values_by_period[period][target] = value
        records.extend(values_by_period.values())
    return pd.DataFrame(records).sort_values(["symbol", "period_label"]).reset_index(drop=True)


def transform_pros_cons(raw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in raw.iterrows():
        for is_pro, column in [(True, "pros"), (False, "cons")]:
            text = clean_text(row.get(column))
            if pd.notna(text):
                rows.append(
                    {
                        "symbol": normalize_symbol(row["company_id"]),
                        "is_pro": is_pro,
                        "category": "Manual Insight",
                        "text": text,
                        "source": "MANUAL",
                        "confidence": 1.0,
                        "generated_at": pd.Timestamp.now("UTC").isoformat(),
                    }
                )
    return pd.DataFrame(rows)


def transform_documents(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.rename(columns={"company_id": "symbol", "annual_report": "annual_report_url"}).copy()
    frame["symbol"] = frame["symbol"].apply(normalize_symbol)
    frame["year_id"] = frame["year"].apply(lambda value: int(value) * 10 + 4 if pd.notna(value) else pd.NA)
    return frame[["symbol", "year_id", "annual_report_url"]].drop_duplicates(["symbol", "year_id"], keep="last").reset_index(drop=True)


def build_health_scores(companies: pd.DataFrame, profit_loss: pd.DataFrame, balance_sheet: pd.DataFrame, cash_flow: pd.DataFrame) -> pd.DataFrame:
    latest_pl = profit_loss.sort_values("year_id").groupby("symbol").tail(1)
    latest_bs = balance_sheet.sort_values("year_id").groupby("symbol").tail(1)
    latest_cf = cash_flow.sort_values("year_id").groupby("symbol").tail(1)
    score = companies[["symbol"]].merge(latest_pl[["symbol", "net_profit_margin_pct", "return_on_assets", "dividend_payout_pct"]], on="symbol", how="left")
    score = score.merge(latest_bs[["symbol", "debt_to_equity", "equity_ratio"]], on="symbol", how="left")
    score = score.merge(latest_cf[["symbol", "cash_conversion_ratio"]], on="symbol", how="left")

    def clamp(value, low=0, high=100):
        if pd.isna(value):
            return 50.0
        return max(low, min(high, float(value)))

    score["profitability_score"] = score["net_profit_margin_pct"].apply(lambda value: clamp(value * 4))
    score["growth_score"] = 50.0
    score["leverage_score"] = score["debt_to_equity"].apply(lambda value: 80.0 if pd.isna(value) else clamp(100 - float(value) * 25))
    score["cashflow_score"] = score["cash_conversion_ratio"].apply(lambda value: clamp(float(value) * 50) if pd.notna(value) else 50.0)
    score["dividend_score"] = score["dividend_payout_pct"].apply(lambda value: clamp(value))
    score["trend_score"] = score["return_on_assets"].apply(lambda value: clamp(value * 4))
    parts = ["profitability_score", "growth_score", "leverage_score", "cashflow_score", "dividend_score", "trend_score"]
    score["overall_score"] = score[parts].mean(axis=1).round(2)
    score["health_label"] = pd.cut(
        score["overall_score"],
        bins=[-1, 40, 55, 70, 85, 101],
        labels=["POOR", "WEAK", "AVERAGE", "GOOD", "EXCELLENT"],
    ).astype(str)
    score["computed_at"] = pd.Timestamp.now("UTC").isoformat()
    return score[
        [
            "symbol",
            "computed_at",
            "overall_score",
            "profitability_score",
            "growth_score",
            "leverage_score",
            "cashflow_score",
            "dividend_score",
            "trend_score",
            "health_label",
        ]
    ]


def main() -> None:
    ensure_dirs()
    raw = load_raw()
    companies_raw = raw["companies"]
    all_symbols = set(companies_raw["id"].dropna())
    for table in ["profitandloss", "balancesheet", "cashflow", "analysis", "prosandcons", "documents"]:
        if table in raw and "company_id" in raw[table].columns:
            all_symbols.update(raw[table]["company_id"].dropna())
    mapping = build_sector_mapping(all_symbols)
    dim_sector = build_dim_sector(mapping)
    dim_company = build_dim_company(companies_raw, mapping, dim_sector, all_symbols)
    fact_balance_sheet = transform_balance_sheet(raw["balancesheet"])
    fact_profit_loss = transform_profit_loss(raw["profitandloss"], fact_balance_sheet)
    fact_cash_flow = transform_cash_flow(raw["cashflow"], fact_profit_loss)
    fact_analysis = transform_analysis(raw["analysis"])
    fact_pros_cons = transform_pros_cons(raw["prosandcons"])
    fact_documents = transform_documents(raw["documents"])
    fact_ml_scores = build_health_scores(dim_company, fact_profit_loss, fact_balance_sheet, fact_cash_flow)
    dim_year = make_dim_year(
        [
            add_year_columns(raw["balancesheet"].copy()),
            add_year_columns(raw["profitandloss"].copy()),
            add_year_columns(raw["cashflow"].copy()),
            add_year_columns(raw["documents"].copy()),
        ]
    )
    dim_health_label = pd.DataFrame(
        [
            {"label_id": 1, "label_name": "EXCELLENT", "min_score": 85, "max_score": 100, "color_hex": "#166534"},
            {"label_id": 2, "label_name": "GOOD", "min_score": 70, "max_score": 84.99, "color_hex": "#15803d"},
            {"label_id": 3, "label_name": "AVERAGE", "min_score": 55, "max_score": 69.99, "color_hex": "#ca8a04"},
            {"label_id": 4, "label_name": "WEAK", "min_score": 40, "max_score": 54.99, "color_hex": "#ea580c"},
            {"label_id": 5, "label_name": "POOR", "min_score": 0, "max_score": 39.99, "color_hex": "#b91c1c"},
        ]
    )

    outputs = {
        "dim_company": dim_company,
        "dim_year": dim_year,
        "dim_sector": dim_sector,
        "dim_health_label": dim_health_label,
        "fact_profit_loss": fact_profit_loss,
        "fact_balance_sheet": fact_balance_sheet,
        "fact_cash_flow": fact_cash_flow,
        "fact_analysis": fact_analysis,
        "fact_ml_scores": fact_ml_scores,
        "fact_pros_cons": fact_pros_cons,
        "fact_documents": fact_documents,
    }
    for name, frame in outputs.items():
        write_csv(frame, CLEAN_DIR / f"{name}.csv")


if __name__ == "__main__":
    main()
