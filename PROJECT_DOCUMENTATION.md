# Nifty 100 Financial Intelligence Dashboard - Project Documentation

## 1. Project Overview

The Nifty 100 Financial Intelligence Dashboard is a data visualization project for analyzing financial and business performance signals of Nifty 100 companies.

The project uses cleaned CSV datasets containing company fundamentals, sector details, financial ratios, profitability indicators, growth metrics, cash-flow data, and machine-generated financial health scores.

The dashboard helps users compare companies, filter by sector or health label, inspect individual company performance, and understand sector-level trends.

## 2. Technology Stack

- Runtime: Node.js
- Server: Native Node HTTP server
- Frontend: HTML, CSS, and JavaScript
- Data format: CSV
- Dashboard type: Static browser dashboard served locally
- Dependencies: No external npm packages required

## 3. Working Modules and Implemented Features

### 3.1 Static Server Module

The `server.js` file starts a small local HTTP server. It serves:

- Dashboard HTML
- CSS styles
- JavaScript logic
- CSV files from the project directory

The dashboard runs at:

```text
http://localhost:4000
```

### 3.2 Dataset Module

The project includes cleaned and raw CSV datasets.

Important cleaned files:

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

For ZIP submission, datasets can be excluded to keep the file size under 5 MB.

### 3.3 Dashboard Features

Implemented dashboard features:

- Company search by symbol or company name
- Sector filter
- Health-label filter
- Company count metric
- Average financial score metric
- Best sector metric
- Weak-rated company count
- Top company ranking table
- Company detail panel
- Sector score leaderboard
- Health distribution chart

### 3.4 Company Detail Module

When a user selects a company row, the detail panel displays:

- Company name and symbol
- Overall score
- Health label
- ROE
- ROCE
- Growth score
- Cash-flow score
- Sub-sector
- Book value
- Company description

## 4. Frontend Module Explanation

The frontend files are inside the `public` folder.

```text
public/index.html
public/styles.css
public/script.js
```

### 4.1 HTML Structure

`index.html` defines the dashboard layout:

- Top header
- Search and filter controls
- Metric cards
- Company table
- Detail side panel
- Sector and health charts

### 4.2 CSS Styling

`styles.css` provides the dashboard design. It uses a clean analytics-style layout with:

- Responsive grid sections
- Metric cards
- Tables
- Filter controls
- Bar charts
- Health label pills

The design is optimized for readability and repeated analysis.

### 4.3 JavaScript Logic

`script.js` handles all dashboard behavior:

- Loads CSV files using `fetch()`
- Parses CSV content in the browser
- Joins company records with score and analysis records
- Applies search and filters
- Calculates summary metrics
- Renders company rows
- Renders sector and health distribution bars
- Updates the company detail panel

The frontend does not require a framework or build step.

## 5. Code Logic and Architecture

### 5.1 Data Loading Flow

1. Browser loads `index.html`.
2. `script.js` fetches required CSV files.
3. CSV text is parsed into JavaScript objects.
4. Company data is merged with financial scores and analysis data by symbol.
5. Filters are populated from available sectors and health labels.
6. Dashboard metrics, tables, charts, and detail panel are rendered.

### 5.2 Filtering Flow

1. User types in search box or changes a filter.
2. JavaScript filters the in-memory company list.
3. Filtered rows are sorted by overall score.
4. Metrics, table, charts, and detail panel are re-rendered.

### 5.3 Folder Structure

```text
public/       Dashboard UI
data/raw/     Original datasets
data/clean/   Cleaned analytical datasets
server.js     Local static server
package.json  Project scripts
```

## 6. Run Instructions

```powershell
cd "C:\Users\KIIT\OneDrive\Documents\New project\nifty100-financial-intelligence"
powershell -ExecutionPolicy Bypass -File .\run-nifty-dashboard.ps1
```

Or:

```powershell
npm start
```

Then open:

```text
http://localhost:4000
```

## 7. Pending Work and Future Improvements

- Add live market price integration.
- Add historical chart visualization for sales, profit, and EPS.
- Add downloadable company reports.
- Add portfolio comparison features.
- Add sector-wise deep-dive pages.
- Add database storage instead of only CSV loading.
- Add backend APIs for filtered financial analytics.
- Add authentication for private dashboards.
- Add more advanced scoring explanations.
- Add deployment support for static hosting platforms.
- Add test cases for CSV parsing and scoring logic.
