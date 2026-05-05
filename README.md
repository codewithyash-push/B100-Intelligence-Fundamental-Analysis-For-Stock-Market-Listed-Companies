# Nifty 100 Financial Intelligence

Interactive dashboard and curated CSV dataset for analyzing Nifty 100 company fundamentals, health scores, sectors, profitability, growth, cash-flow strength, and trend signals.

## Features

- Company search by name or symbol
- Sector and health-label filters
- Top-company ranking by overall financial score
- Company detail panel with ROE, ROCE, growth, cash-flow, and summary data
- Sector score leaderboard
- Health-label distribution
- No external runtime dependencies

## Run Locally

```bash
npm start
```

Open:

```text
http://localhost:4000
```

## Data

Cleaned datasets live in `data/clean`:

- `dim_company.csv`
- `dim_sector.csv`
- `dim_health_label.csv`
- `fact_ml_scores.csv`
- `fact_analysis.csv`
- `fact_profit_loss.csv`
- `fact_balance_sheet.csv`
- `fact_cash_flow.csv`
- `fact_documents.csv`
- `fact_pros_cons.csv`

Raw source CSVs live in `data/raw`.

## ETL

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

Extract from a MariaDB/MySQL dump:

```bash
python etl/01_extract_from_mysql.py path/to/scriptticker.sql
```

Or extract from the downloaded Excel exports folder:

```bash
python etl/01_extract_from_mysql.py "C:\Users\KIIT\Downloads"
```

Regenerate the clean star-schema CSVs:

```bash
python etl/02_clean_and_transform.py
```

Load PostgreSQL with idempotent upserts:

```bash
set DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/nifty100
python etl/03_load_to_warehouse.py
```

## Project Structure

```text
public/       Dashboard UI
data/raw/     Original CSV exports
data/clean/   Clean analytical CSV tables
etl/          Extract, transform, and warehouse-load pipelines
server.js     Small static file server
```
