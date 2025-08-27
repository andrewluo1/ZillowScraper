# PDF Embedder + Zillow Scraper

## How It Works
- **PDF Script**  
  - Loads PDFs from `data/`  
  - Splits into text chunks  
  - Embeds with OpenAI  
  - Saves to a local `chroma_db` for retrieval

- **Zillow Script**  
  - Reads Zillow links from an Excel file  
  - Uses Playwright to open each page  
  - Extracts **list price**, **Zestimate**, and **title**  
  - Saves results to `zillow_prices.csv`

---

## How to Run

### PDF Embedding
```bash
pip install langchain-community langchain-openai langchain-chroma python-dotenv
