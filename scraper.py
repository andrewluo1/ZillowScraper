import asyncio, csv, os, re, time, random, urllib.parse, argparse
from dataclasses import dataclass
from typing import Optional, List, Tuple
from openpyxl import load_workbook
from playwright.async_api import async_playwright, TimeoutError as PwTimeout

#tunables
NAV_TIMEOUT_MS = 30_000
SEL_TIMEOUT_MS = 12_000
ROW_TIMEOUT_SEC = 60
BASE_DELAY_MS = (900, 1800)
OUTPUT_CSV = "zillow_prices.csv"
HEADLESS_DEFAULT = False  
CONCURRENCY = 1           

@dataclass
class InputRow:
    row_index: int
    url: str

@dataclass
class ResultRow:
    row_index: int
    url: str
    status: str    
    list_price: str
    zestimate: str
    title: str

def ts(): return time.strftime("%H:%M:%S")
def clean(s: Optional[str]) -> str: return re.sub(r"\s+", " ", s or "").strip()
async def jitter(): await asyncio.sleep(random.uniform(*BASE_DELAY_MS)/1000)

def read_zillow_hyperlinks(xlsx_path: str, sheet: str, col_header: Optional[str], col_index: Optional[int], max_rows: Optional[int]) -> List[InputRow]:
    if not os.path.exists(xlsx_path): raise FileNotFoundError(f"Excel not found: {xlsx_path}")
    wb = load_workbook(xlsx_path, data_only=True)
    if sheet not in wb.sheetnames: raise ValueError(f"Sheet '{sheet}' not found. Sheets: {wb.sheetnames}")
    ws = wb[sheet]

    header_cells = next(ws.iter_rows(min_row=1, max_row=1))
    headers_raw = [str(c.value).strip() if c.value is not None else "" for c in header_cells]

    # Resolve target column
    if col_index is not None:
        idx0 = col_index - 1
        if not (0 <= idx0 < len(headers_raw)):
            raise ValueError(f"col_index {col_index} out of range 1..{len(headers_raw)}")
        target_col = idx0 + 1
    elif col_header is not None:
        norm = lambda s: (s or "").replace("\xa0"," ").strip().lower()
        want = norm(col_header)
        target_col = None
        for j,c in enumerate(header_cells, start=1):
            if norm(str(c.value) if c.value is not None else "") == want:
                target_col = j; break
        if target_col is None:
            raise ValueError(f"Header '{col_header}' not found. Seen: {headers_raw}")
    else:
        raise ValueError("Provide --col or --col_index")

    items: List[InputRow] = []
    for r in ws.iter_rows(min_row=2):
        cell = r[target_col-1]
        if cell.hyperlink and cell.hyperlink.target:
            url = cell.hyperlink.target
            if "zillow.com" in url:
                items.append(InputRow(row_index=cell.row, url=url))
        if max_rows and len(items) >= max_rows: break
    return items

async def human_check(page) -> bool:
    u = page.url.lower()
    if "/captcha/" in u: return True
    try:
        txt = (await page.locator("body").text_content(timeout=3000) or "").lower()
        if "verify you are a human" in txt or "please verify" in txt: return True
    except Exception: pass
    return False

async def goto(page, url: str):
    try:
        return await page.goto(url, wait_until="networkidle", timeout=NAV_TIMEOUT_MS)
    except PwTimeout:
        return await page.goto(url, wait_until="domcontentloaded", timeout=NAV_TIMEOUT_MS)

PRICE_SELECTORS = [
    '[data-testid="price"]',
    '[data-test="home-details-summary-headline-price"]',
    'span:has-text("$")'
]
ZEST_SELECTORS = [
    '[data-testid="zestimate"]',
    'span:has-text("Zestimate")',
    'div:has-text("Zestimate")'
]

async def extract_prices(page) -> Tuple[str,str,str]:
    title = clean(await page.title())

    # List price
    list_price = ""
    for sel in PRICE_SELECTORS:
        try:
            el = page.locator(sel).first
            txt = clean(await el.text_content(timeout=SEL_TIMEOUT_MS))
            if "$" in txt and re.search(r"\d", txt):
                m = re.search(r"\$[\d,\.]+", txt)
                list_price = m.group(0) if m else txt
                break
        except Exception:
            pass

    zestimate = ""

    for sel in ZEST_SELECTORS:
        try:
            txt = clean(await page.locator(sel).first.text_content(timeout=2000))
            m = re.search(r"\$[\d,\.]+", txt)
            if m: zestimate = m.group(0); break
        except Exception:
            pass
    if not zestimate:
        try:
            body = clean(await page.locator("body").text_content(timeout=3000))
            if "zestimate" in body.lower():
                m = re.search(r"Zestimate[^$]*\$[\d,\.]+", body, re.I)
                if m:
                    m2 = re.search(r"\$[\d,\.]+", m.group(0))
                    if m2: zestimate = m2.group(0)
        except Exception:
            pass

    return list_price, zestimate, title

async def process_item(pw, item: InputRow, headless: bool) -> ResultRow:
    browser = await pw.chromium.launch(headless=headless, args=["--no-sandbox","--disable-blink-features=AutomationControlled"])
    context = await browser.new_context(
        user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
        viewport={"width": 1280, "height": 800},
    )
    page = await context.new_page()

    try:
        await asyncio.wait_for(goto(page, item.url), timeout=ROW_TIMEOUT_SEC)
        if await human_check(page):
            return ResultRow(item.row_index, page.url, "captcha", "", "", "")
        lp, ze, title = await extract_prices(page)
        status = "ok" if lp or ze else "no_price"
        return ResultRow(item.row_index, page.url, status, lp, ze, title)
    except asyncio.TimeoutError:
        return ResultRow(item.row_index, item.url, "failed", "", "", "")
    except PwTimeout:
        return ResultRow(item.row_index, item.url, "failed", "", "", "")
    except Exception as e:
        return ResultRow(item.row_index, item.url, f"failed:{e.__class__.__name__}", "", "", "")
    finally:
        await context.close()
        await browser.close()

def ensure_csv(path: str):
    exists = os.path.exists(path)
    f = open(path, "a", newline="", encoding="utf-8")
    w = csv.writer(f)
    if not exists:
        w.writerow(["excel_row","url","status","list_price","zestimate","title"])
        f.flush()
    return f, w

async def main(args):
    items = read_zillow_hyperlinks(args.excel, args.sheet, args.col, args.col_index, args.max_rows)
    print(f"[{ts()}] Loaded {len(items)} Zillow hyperlinks from Excel")

    f, writer = ensure_csv(OUTPUT_CSV)

    async with async_playwright() as pw:
        for i, item in enumerate(items, 1):
            print(f"[{ts()}] ({i}/{len(items)}) Row {item.row_index} → {item.url}")
            res = await process_item(pw, item, headless=not args.headful if args.headless is False else False)
            writer.writerow([res.row_index, res.url, res.status, res.list_price, res.zestimate, res.title])
            f.flush()
            await jitter()

    f.close()
    print(f"[{ts()}] Done → {OUTPUT_CSV}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fetch Zillow prices from Excel hyperlinks")
    ap.add_argument("--excel", required=True, help="Path to .xlsx")
    ap.add_argument("--sheet", required=True, help="Sheet name (e.g., Sheet1)")
    ap.add_argument("--col", required=False, help="Header text of the Zillow column (e.g., 'Zillow')")
    ap.add_argument("--col_index", type=int, required=False, help="1-based column index of the Zillow column")
    ap.add_argument("--max_rows", type=int, default=None, help="Limit rows (for testing)")
    ap.add_argument("--headful", action="store_true", help="Show browser window")
    ap.add_argument("--headless", action="store_true", help="Force headless (overrides headful)")
    args = ap.parse_args()
    if args.headless: args.headful = False
    asyncio.run(main(args))



