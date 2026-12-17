import csv
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "products.csv"
OUTPUT_FILE = BASE_DIR / "price_history.csv"
LOG_FILE = BASE_DIR / "tracker.log"

REQUEST_TIMEOUT_MS = 15000
REQUEST_DELAY_SECONDS = 1.5

CURRENCY_SYMBOLS = {
    "£": "GBP",
    "$": "USD",
    "€": "EUR",
}


def setup_logging() -> None:
    """Configure file and console logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def parse_price(raw_text: str) -> tuple[str, str]:
    """Extract numeric price and ISO currency code from raw price text."""
    text = raw_text.strip()
    currency = ""
    for symbol, code in CURRENCY_SYMBOLS.items():
        if symbol in text:
            currency = code
            break

    match = re.search(r"[\d.,]+", text)
    price = match.group(0).replace(",", "") if match else ""
    return price, currency


def fetch_product_price(page: Page, url: str, variant: str) -> tuple[str, str, str]:
    """Open product page, select target variant if provided, and return (price, currency, status)."""
    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=REQUEST_TIMEOUT_MS)
        if response is None or response.status >= 400:
            status_code = response.status if response else "NO_RESPONSE"
            logging.error("HTTP %s for %s", status_code, url)
            return "", "", "REQUEST_FAILED"
    except PlaywrightError as exc:
        logging.error("Navigation failed for %s: %s", url, exc)
        return "", "", "REQUEST_FAILED"

    if variant:
        variant_btn = page.locator(f"div.swatches button.swatch[value='{variant}']")
        if variant_btn.count() == 0:
            logging.warning("Variant '%s' not found on %s", variant, url)
            return "", "", "VARIANT_NOT_FOUND"

        btn_class = variant_btn.first.get_attribute("class") or ""
        if variant_btn.first.is_disabled() or "disabled" in btn_class.split():
            logging.warning("Variant '%s' is unavailable/disabled on %s", variant, url)
            return "", "", "VARIANT_UNAVAILABLE"

        variant_btn.first.click()

    price_el = page.locator("h4.price")
    if price_el.count() == 0:
        logging.warning("Price element not found on %s", url)
        return "", "", "MISSING_PRICE"

    price, currency = parse_price(price_el.first.inner_text())
    if not price:
        logging.warning("Empty price value on %s", url)
        return "", "", "MISSING_PRICE"

    return price, currency, "SUCCESS"


def run_tracker() -> None:
    """Read products from CSV, fetch variant prices via Playwright, and append to history CSV."""
    setup_logging()

    if not INPUT_FILE.exists():
        logging.error("Input file not found: %s", INPUT_FILE)
        return

    with INPUT_FILE.open("r", encoding="utf-8", newline="") as infile:
        reader = csv.DictReader(infile)
        products = [
            {k.strip(): (v or "").strip() for k, v in row.items() if k is not None}
            for row in reader
        ]

    file_is_new = not OUTPUT_FILE.exists() or OUTPUT_FILE.stat().st_size == 0

    with (
        sync_playwright() as p,
        OUTPUT_FILE.open("a", encoding="utf-8", newline="") as outfile,
    ):
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        fieldnames = [
            "product_id",
            "variant",
            "url",
            "timestamp",
            "price",
            "currency",
            "status",
        ]
        writer = csv.DictWriter(outfile, fieldnames=fieldnames)

        if file_is_new:
            writer.writeheader()

        try:
            for index, row in enumerate(products):
                product_id = row.get("product_id", "")
                url = row.get("url", "")
                variant = row.get("variant", "")
                if not url:
                    continue

                timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                price, currency, status = fetch_product_price(page, url, variant)

                writer.writerow(
                    {
                        "product_id": product_id,
                        "variant": variant,
                        "url": url,
                        "timestamp": timestamp,
                        "price": price,
                        "currency": currency,
                        "status": status,
                    }
                )
                logging.info(
                    "%s (variant=%s) -> %s (%s %s)",
                    product_id,
                    variant or "-",
                    status,
                    price or "-",
                    currency,
                )

                if index < len(products) - 1:
                    time.sleep(REQUEST_DELAY_SECONDS)
        finally:
            browser.close()


if __name__ == "__main__":
    run_tracker()
