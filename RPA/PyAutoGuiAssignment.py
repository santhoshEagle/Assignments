import os
import time
from datetime import datetime

import openpyxl
import pyautogui
from openpyxl.styles import Font
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

URL = "https://www.screener.in/company/RELIANCE/consolidated/"


def fetch_reliance_6m_data():
    """Open Chrome, load Screener.in, switch chart to 6M, and extract price + 6M chart data."""
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)

    try:
        driver.get(URL)
        wait = WebDriverWait(driver, 30)

        # Wait for the page ratios to load
        wait.until(EC.presence_of_element_located((By.ID, "top-ratios")))
        wait = WebDriverWait(driver, 10)
        # Click the 6m button on the chart so the 6-month chart data loads
        six_m_btn = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "button[name='days'][value='180']")
            )
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", six_m_btn)
        six_m_btn.click()
        time.sleep(10)  # Allow Screener's 6M chart request to finish

        # Read the 6-month chart JSON directly from Chrome's session
        chart_json = driver.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            (async () => {
                try {
                    const resources = performance.getEntriesByType('resource')
                        .map(r => r.name)
                        .filter(u => u.includes('/api/company/') && u.includes('/chart/') && u.includes('days=180'));

                    let apiUrl = resources.length ? resources[resources.length - 1] : null;
                    if (!apiUrl) {
                        const info = document.getElementById('company-info');
                        const cid = info.getAttribute('data-warehouse-id') || info.getAttribute('data-company-id');
                        apiUrl = `/api/company/${cid}/chart/?q=Price-DMA50-DMA200-Volume&days=180&consolidated=true`;
                    }

                    const resp = await fetch(apiUrl);
                    const data = await resp.json();
                    done(data);
                } catch (err) {
                    done({ error: err.toString() });
                }
            })();
            """
        )

        if "error" in chart_json:
            raise RuntimeError(f"Failed to fetch chart data: {chart_json['error']}")

        # Extract 6-month daily prices from the Price dataset
        prices = []
        for dataset in chart_json.get("datasets", []):
            if dataset.get("metric") == "Price" or "Price" in dataset.get("label", ""):
                prices = [float(point[1]) for point in dataset["values"] if point[1] is not None]
                break

        if not prices:
            raise RuntimeError("No price points found in the 6-month chart data.")

        # Try reading the displayed Current Price from the page; fall back to latest chart price
        current_price = prices[-1]
        try:
            ratios = driver.find_elements(By.CSS_SELECTOR, "#top-ratios li")
            for item in ratios:
                if "Current Price" in item.text:
                    num_text = item.find_element(By.CSS_SELECTOR, ".number").text.replace(",", "").strip()
                    current_price = float(num_text)
                    break
        except Exception:
            pass

        high_6m = max(prices)
        low_6m = min(prices)
        close_6m = prices[-1]

        return current_price, high_6m, low_6m, close_6m

    finally:
        driver.quit()


def calculate_pivots_and_signal(price, high, low, close):
    """Calculate 6-month Pivot Point (PP), R1, and S1, then decide Invest / Sold / Hold."""
    pp = (high + low + close) / 3
    r1 = (2 * pp) - low
    s1 = (2 * pp) - high

    if price > r1:
        comment = "Invest the amount (Price is above 6M R1)"
    elif price < s1:
        comment = "Sold (Price is below 6M S1)"
    else:
        comment = "Hold (Price is near 6M PP, between S1 and R1)"

    return pp, r1, s1, comment


def save_to_excel_and_screenshot(fetched_data, comment):
    """Write the row to a dated Excel file, open it in Microsoft Excel, and take a screenshot."""
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

    excel_file = os.path.abspath(f"daily_report_{date_str}.xlsx")
    screenshot_file = os.path.abspath(f"daily_report_{date_str}.png")

    # Append to today's report if it already exists, otherwise create a new workbook
    if os.path.exists(excel_file):
        wb = openpyxl.load_workbook(excel_file)
        ws = wb.active
    else:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Daily Stock Report"
        headers = ["Date & Time", "Fetched Data", "Comment"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

    # Add the new row with the 3 required columns
    ws.append([timestamp, fetched_data, comment])

    # Auto-adjust column widths so all text is visible in the screenshot
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max_len + 4

    wb.save(excel_file)
    print(f"Saved Excel report: {excel_file}")

    # Open the saved workbook in Microsoft Excel
    os.startfile(excel_file)
    time.sleep(10)  # Wait for Microsoft Excel to open and render

    # Dismiss the "Unlicensed Product" popup
    pyautogui.hotkey("alt", "f4")
    time.sleep(5)
    pyautogui.hotkey("alt", "f4")
    time.sleep(5)
    pyautogui.hotkey("alt", "f4")
    time.sleep(5)


    # Maximize the Excel window and capture the screenshot
    #pyautogui.hotkey("win", "up")
    #time.sleep(1.5)

    screenshot = pyautogui.screenshot()
    screenshot.save(screenshot_file)
    print(f"Saved screenshot: {screenshot_file}")

    #close Microsoft Excel after taking the screenshot
    pyautogui.hotkey("alt", "f4")


def main():
    print("Opening Chrome and fetching RELIANCE 6-month data from Screener.in...")
    price, high_6m, low_6m, close_6m = fetch_reliance_6m_data()

    pp, r1, s1, comment = calculate_pivots_and_signal(price, high_6m, low_6m, close_6m)

    fetched_data = (
        f"RELIANCE | Price: Rs.{price:.2f} | "
        f"6M High: Rs.{high_6m:.2f} | 6M Low: Rs.{low_6m:.2f} | "
        f"PP: Rs.{pp:.2f} | R1: Rs.{r1:.2f} | S1: Rs.{s1:.2f}"
    )

    print(fetched_data)
    print(f"Signal: {comment}")

    save_to_excel_and_screenshot(fetched_data, comment)


if __name__ == "__main__":
    main()