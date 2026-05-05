from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Iterable

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "clean"
SECTOR_MAPPING_PATH = DATA_DIR / "sector_mapping.csv"

SOURCE_TABLES = [
    "companies",
    "analysis",
    "balancesheet",
    "profitandloss",
    "cashflow",
    "prosandcons",
    "documents",
]

SYMBOL_ALIASES = {
    "AGTL": "ATGL",
}

MONTH_TO_QUARTER = {
    "Mar": "Q4",
    "Jun": "Q1",
    "Sep": "Q2",
    "Dec": "Q3",
}

SECTOR_DESCRIPTIONS = {
    "Auto": "Automobile and auto component companies.",
    "Aviation": "Airline and aviation services companies.",
    "Banking": "Public and private sector banks.",
    "Cement": "Cement and building material producers.",
    "Consumer Goods": "FMCG, food, beverages, and household product companies.",
    "Energy": "Oil, gas, coal, and integrated energy businesses.",
    "Healthcare": "Pharmaceutical, hospital, and healthcare companies.",
    "Holding Company": "Investment holding and diversified conglomerate entities.",
    "Industrials": "Capital goods, defense, engineering, and industrial technology companies.",
    "Insurance": "Life and general insurance companies.",
    "Internet": "Consumer internet and digital platform companies.",
    "IT": "Information technology services companies.",
    "Materials": "Steel, metals, chemicals, and diversified material companies.",
    "NBFC": "Non-bank finance companies and lending institutions.",
    "Paint": "Paints and decorative coatings companies.",
    "Ports & Logistics": "Ports, logistics, and transport infrastructure companies.",
    "Power": "Power generation, transmission, and utilities companies.",
    "Realty": "Real estate development companies.",
    "Retail": "Retail chains and consumer commerce companies.",
    "Telecom": "Telecommunication services companies.",
    "Travel & Railways": "Railway-linked travel and ticketing services.",
    "Unclassified": "Companies requiring manual sector validation.",
}

SECTOR_OVERRIDES = {
    "ABB": ("Healthcare", "Pharmaceuticals"),
    "ADANIENSOL": ("Power", "Power Transmission"),
    "ADANIENT": ("Holding Company", "Diversified Conglomerate"),
    "ADANIGREEN": ("Power", "Renewable Energy"),
    "ADANIPORTS": ("Ports & Logistics", "Ports"),
    "ADANIPOWER": ("Power", "Thermal Power"),
    "AMBUJACEM": ("Cement", "Cement"),
    "APOLLOHOSP": ("Healthcare", "Hospitals"),
    "ASIANPAINT": ("Paint", "Decorative Paints"),
    "ATGL": ("Energy", "City Gas Distribution"),
    "AXISBANK": ("Banking", "Private Sector Bank"),
    "BAJAJ-AUTO": ("Auto", "Two-Wheelers"),
    "BAJAJFINSV": ("NBFC", "Diversified Financial Services"),
    "BAJAJHLDNG": ("Holding Company", "Investments"),
    "BAJFINANCE": ("NBFC", "Consumer Finance"),
    "BANKBARODA": ("Banking", "Public Sector Bank"),
    "BEL": ("Industrials", "Defense Electronics"),
    "BHARTIARTL": ("Telecom", "Telecom Services"),
    "BHEL": ("Industrials", "Heavy Electrical Equipment"),
    "BOSCHLTD": ("Auto", "Auto Components"),
    "BPCL": ("Energy", "Oil Marketing"),
    "BRITANNIA": ("Consumer Goods", "Packaged Foods"),
    "CANBK": ("Banking", "Public Sector Bank"),
    "CHOLAFIN": ("NBFC", "Vehicle and SME Finance"),
    "CIPLA": ("Healthcare", "Pharmaceuticals"),
    "COALINDIA": ("Energy", "Coal Mining"),
    "DABUR": ("Consumer Goods", "FMCG"),
    "DIVISLAB": ("Healthcare", "Pharmaceuticals"),
    "DLF": ("Realty", "Real Estate Development"),
    "DMART": ("Retail", "Grocery Retail"),
    "DRREDDY": ("Healthcare", "Pharmaceuticals"),
    "EICHERMOT": ("Auto", "Commercial Vehicles and Motorcycles"),
    "GAIL": ("Energy", "Gas Transmission"),
    "GODREJCP": ("Consumer Goods", "FMCG"),
    "GRASIM": ("Materials", "Diversified Materials"),
    "HAL": ("Industrials", "Aerospace and Defense"),
    "HAVELLS": ("Industrials", "Electrical Equipment"),
    "HCLTECH": ("IT", "IT Services"),
    "HDFCBANK": ("Banking", "Private Sector Bank"),
    "HDFCLIFE": ("Insurance", "Life Insurance"),
    "HEROMOTOCO": ("Auto", "Two-Wheelers"),
    "HINDALCO": ("Materials", "Non-Ferrous Metals"),
    "HINDUNILVR": ("Consumer Goods", "FMCG"),
    "ICICIBANK": ("Banking", "Private Sector Bank"),
    "ICICIGI": ("Insurance", "General Insurance"),
    "ICICIPRULI": ("Insurance", "Life Insurance"),
    "INDIGO": ("Aviation", "Airlines"),
    "INDUSINDBK": ("Banking", "Private Sector Bank"),
    "INFY": ("IT", "IT Services"),
    "IOC": ("Energy", "Oil Marketing"),
    "IRCTC": ("Travel & Railways", "Travel Services"),
    "IRFC": ("NBFC", "Infrastructure Finance"),
    "ITC": ("Consumer Goods", "Diversified FMCG"),
    "JINDALSTEL": ("Materials", "Steel"),
    "JIOFIN": ("NBFC", "Diversified Financial Services"),
    "JSWENERGY": ("Power", "Power Generation"),
    "JSWSTEEL": ("Materials", "Steel"),
    "KOTAKBANK": ("Banking", "Private Sector Bank"),
    "LICI": ("Insurance", "Life Insurance"),
    "LODHA": ("Realty", "Real Estate Development"),
    "LT": ("Industrials", "Engineering and Construction"),
    "LTIM": ("IT", "IT Services"),
    "M&M": ("Auto", "Passenger and Utility Vehicles"),
    "MARUTI": ("Auto", "Passenger Vehicles"),
    "MOTHERSON": ("Auto", "Auto Components"),
    "NAUKRI": ("Internet", "Online Classifieds"),
    "NESTLEIND": ("Consumer Goods", "Packaged Foods"),
    "NHPC": ("Power", "Hydroelectric Power"),
    "NTPC": ("Power", "Power Generation"),
    "ONGC": ("Energy", "Upstream Oil and Gas"),
    "PFC": ("NBFC", "Power Finance"),
    "PIDILITIND": ("Materials", "Specialty Chemicals"),
    "PNB": ("Banking", "Public Sector Bank"),
    "POWERGRID": ("Power", "Power Transmission"),
    "RECLTD": ("NBFC", "Power Finance"),
    "RELIANCE": ("Energy", "Integrated Energy"),
    "SBILIFE": ("Insurance", "Life Insurance"),
    "SBIN": ("Banking", "Public Sector Bank"),
    "SHREECEM": ("Cement", "Cement"),
    "SHRIRAMFIN": ("NBFC", "Retail Lending"),
    "SIEMENS": ("Industrials", "Industrial Technology"),
    "SUNPHARMA": ("Healthcare", "Pharmaceuticals"),
    "TATACONSUM": ("Consumer Goods", "Packaged Foods and Beverages"),
    "TATAMOTORS": ("Auto", "Passenger and Commercial Vehicles"),
    "TATAPOWER": ("Power", "Integrated Power Utilities"),
    "TATASTEEL": ("Materials", "Steel"),
    "TCS": ("IT", "IT Services"),
    "TECHM": ("IT", "IT Services"),
    "TITAN": ("Retail", "Jewellery and Wearables"),
    "TORNTPHARM": ("Healthcare", "Pharmaceuticals"),
    "TRENT": ("Retail", "Fashion Retail"),
    "TVSMOTOR": ("Auto", "Two-Wheelers"),
    "ULTRACEMCO": ("Cement", "Cement"),
    "UNIONBANK": ("Banking", "Public Sector Bank"),
    "UNITDSPR": ("Consumer Goods", "Alcoholic Beverages"),
    "VBL": ("Consumer Goods", "Beverages"),
    "VEDL": ("Materials", "Diversified Metals and Mining"),
    "WIPRO": ("IT", "IT Services"),
    "ZOMATO": ("Internet", "Food Delivery and Quick Commerce"),
    "ZYDUSLIFE": ("Healthcare", "Pharmaceuticals"),
}


def ensure_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)


def clean_nulls(df: pd.DataFrame) -> pd.DataFrame:
    return df.replace(
        {
            "NULL": pd.NA,
            "Null": pd.NA,
            "null": pd.NA,
            "": pd.NA,
            "\\N": pd.NA,
        }
    )


def clean_text(value):
    if pd.isna(value):
        return pd.NA
    return re.sub(r"\s+", " ", str(value)).strip()


def normalize_symbol(value):
    if pd.isna(value):
        return pd.NA
    symbol = str(value).strip().upper()
    return SYMBOL_ALIASES.get(symbol, symbol)


def to_number(value):
    if pd.isna(value):
        return pd.NA
    text = str(value).strip().replace(",", "")
    if text in {"", "-", "NULL", "Null", "null"}:
        return pd.NA
    text = text.replace("%", "")
    try:
        return float(text)
    except ValueError:
        return pd.NA


def safe_divide(numerator, denominator):
    if pd.isna(numerator) or pd.isna(denominator):
        return pd.NA
    try:
        denominator = float(denominator)
        if denominator == 0 or math.isclose(denominator, 0):
            return pd.NA
        return float(numerator) / denominator
    except (TypeError, ValueError, ZeroDivisionError):
        return pd.NA


def parse_year_label(value) -> dict:
    if pd.isna(value):
        return {
            "year_id": pd.NA,
            "year_label": pd.NA,
            "fiscal_year": pd.NA,
            "quarter": pd.NA,
            "is_ttm": False,
            "is_half_year": False,
            "sort_order": pd.NA,
        }
    text = clean_text(value)
    upper = str(text).upper()
    if upper == "TTM":
        return {
            "year_id": 99999,
            "year_label": "TTM",
            "fiscal_year": pd.NA,
            "quarter": "TTM",
            "is_ttm": True,
            "is_half_year": False,
            "sort_order": 99999,
        }

    match = re.match(r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[\s-]+(\d{2,4})(?:\s+.*)?$", str(text), re.I)
    if match:
        month = match.group(1).title()
        raw_year = int(match.group(2))
        fiscal_year = 2000 + raw_year if raw_year < 100 else raw_year
        quarter = MONTH_TO_QUARTER.get(month, "Q4")
        quarter_number = int(quarter[1]) if quarter.startswith("Q") else 4
        return {
            "year_id": fiscal_year * 10 + quarter_number,
            "year_label": f"{month} {fiscal_year}",
            "fiscal_year": fiscal_year,
            "quarter": quarter,
            "is_ttm": False,
            "is_half_year": quarter == "Q2",
            "sort_order": fiscal_year * 10 + quarter_number,
        }

    year_match = re.match(r"^(\d{4})$", str(text))
    if year_match:
        fiscal_year = int(year_match.group(1))
        return {
            "year_id": fiscal_year * 10 + 4,
            "year_label": f"Mar {fiscal_year}",
            "fiscal_year": fiscal_year,
            "quarter": "Q4",
            "is_ttm": False,
            "is_half_year": False,
            "sort_order": fiscal_year * 10 + 4,
        }

    half_year_match = re.match(r"^(\d{4})\.5$", str(text))
    if half_year_match:
        fiscal_year = int(half_year_match.group(1))
        return {
            "year_id": fiscal_year * 10 + 2,
            "year_label": f"Sep {fiscal_year}",
            "fiscal_year": fiscal_year,
            "quarter": "Q2",
            "is_ttm": False,
            "is_half_year": True,
            "sort_order": fiscal_year * 10 + 2,
        }

    raise ValueError(f"Unsupported year value: {value!r}")


def add_year_columns(df: pd.DataFrame, year_column: str = "year") -> pd.DataFrame:
    parsed = df[year_column].apply(parse_year_label).apply(pd.Series)
    return pd.concat([df.drop(columns=[year_column]), parsed], axis=1)


def make_dim_year(frames: Iterable[pd.DataFrame]) -> pd.DataFrame:
    year_frames = []
    for frame in frames:
        cols = [c for c in ["year_id", "year_label", "fiscal_year", "quarter", "is_ttm", "is_half_year", "sort_order"] if c in frame.columns]
        if cols:
            year_frames.append(frame[cols])
    if not year_frames:
        return pd.DataFrame(columns=["year_id", "year_label", "fiscal_year", "quarter", "is_ttm", "is_half_year", "sort_order"])
    return (
        pd.concat(year_frames, ignore_index=True)
        .dropna(subset=["year_id"])
        .drop_duplicates(subset=["year_id"])
        .sort_values("sort_order")
        .reset_index(drop=True)
    )


def parse_analysis_metric(value) -> tuple[str | None, float | None]:
    if pd.isna(value):
        return None, pd.NA
    text = clean_text(value)
    period = None
    if re.search(r"\b10\s*Years?\b", text, re.I):
        period = "10Y"
    elif re.search(r"\b5\s*Years?\b", text, re.I):
        period = "5Y"
    elif re.search(r"\b3\s*Years?\b", text, re.I):
        period = "3Y"
    elif re.search(r"\b1\s*Year\b|Last\s+Year", text, re.I):
        period = "1Y"
    elif re.search(r"\bTTM\b", text, re.I):
        period = "TTM"
    numbers = re.findall(r"[-+]?\d+(?:\.\d+)?", text.replace(",", ""))
    value_pct = float(numbers[-1]) if numbers else pd.NA
    return period, value_pct


def normalize_numeric_columns(df: pd.DataFrame, skip: set[str] | None = None) -> pd.DataFrame:
    skip = skip or set()
    for column in df.columns:
        if column in skip:
            continue
        converted = df[column].apply(to_number)
        if converted.notna().any():
            df[column] = converted
    return df


def write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Wrote {len(df):,} rows to {path.relative_to(PROJECT_ROOT)}")
