# PDF Embedder + Zillow Scraper

## How It Works

PDF Script:
- Loads PDFs from `data/`
- Splits into text chunks
- Embeds with OpenAI
- Saves to a local `chroma_db` for retrieval

Zillow Script:
- Reads Zillow links from an Excel file
- Uses Playwright to open each page
- Extracts list price, Zestimate, and title
- Saves results to `zillow_prices.csv`

## How to Run

### PDF Embedding
1. Install:
   pip install langchain-community langchain-openai langchain-chroma python-dotenv
2. Place PDFs in the `data/` folder.
3. Create a `.env` file with:
   OPENAI_API_KEY=your_key_here
4. Run:
   python pdf_script.py

### Zillow Scraper
1. Install:
   pip install playwright openpyxl
   playwright install
2. Ensure your Excel file has a column of Zillow hyperlinks.
3. Run:
   python scraper.py --excel listings.xlsx --sheet Sheet1 --col Zillow
4. Options:
   --max_rows 10   → test mode
   --headful       → see browser actions
   --headless      → silent mode
5. Results will be saved to:
   zillow_prices.csv
