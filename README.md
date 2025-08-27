PDF Embedder + Zillow Scraper
How It Works

PDF Script

Loads PDFs from data/

Splits into text chunks

Embeds with OpenAI

Saves to a local chroma_db for retrieval

Zillow Script

Reads Zillow links from an Excel file

Uses Playwright to open each page

Extracts list price, Zestimate, and title

Saves results to zillow_prices.csv

How to Run
PDF Embedding

Install:

pip install langchain-community langchain-openai langchain-chroma python-dotenv


Place PDFs in the data/ folder.

Create a .env file with:

OPENAI_API_KEY=your_key_here


Run:

python pdf_script.py

Zillow Scraper

Install:

pip install playwright openpyxl
playwright install


Ensure your Excel file has a column of Zillow hyperlinks.

Run:

python scraper.py --excel listings.xlsx --sheet Sheet1 --col Zillow


Options:

--max_rows 10 → test mode

--headful → see browser actions

--headless → silent mode

Results will be saved to:

zillow_prices.csv
