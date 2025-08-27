# Zillow Price Scraper

## How It Works
- Reads Zillow hyperlinks from an Excel file
- Opens each page with Playwright
- Extracts:
  - Listing price
  - Zestimate
  - Page title
- Saves results to `zillow_prices.csv`

## How to Run

### 1. Install Dependencies
pip install playwright openpyxl
playwright install

### 2. Prepare Excel File
- Add a column with Zillow hyperlinks (must include header text like "Zillow")
- Example:
  | Address      | Zillow (Hyperlink)     |
  |--------------|------------------------|
  | 123 Main St  | https://zillow.com/... |

### 3. Run Script
python scraper.py --excel listings.xlsx --sheet Sheet1 --col Zillow

### 4. Options
--max_rows 10   → test mode, only scrape first 10 rows  
--headful       → show browser actions  
--headless      → silent run mode  

### 5. Output
- Results are saved to:
  zillow_prices.csv
- Columns include:
  excel_row, url, status, list_price, zestimate, title
