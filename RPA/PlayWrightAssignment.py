from playwright.sync_api import sync_playwright

URL = "https://www.cricbuzz.com/cricket-match/live-scores"
HEADLESS = False  # Change to True once verified


def format_match_output(raw_text):
    """Parse raw Cricbuzz card lines into Title, Team scores, and Status."""
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    ignore = {
        "live score",
        "scorecard",
        "full commentary",
        "news",
        "schedule",
        "points table",
        "live",
    }
    clean_lines = [l for l in lines if l.lower() not in ignore]

    if not clean_lines:
        return "Could not parse match details."

    title = clean_lines[0].split(",")[0].strip()
    status = clean_lines[-1] if len(clean_lines) > 1 else ""
    middle = clean_lines[1:-1]

    score_lines = []
    i = 0
    while i < len(middle):
        line = middle[i]
        # Skip venue/match-type metadata lines
        if "•" in line or any(k in line for k in ("Test", "ODI", "T20", "Match")):
            i += 1
            continue
        # Pair team name with its score on the next line (e.g., "AUS" + "379 & 0-0")
        if i + 1 < len(middle) and middle[i + 1][0].isdigit():
            score_lines.append(f"{line} - {middle[i + 1]}")
            i += 2
        else:
            score_lines.append(line)
            i += 1

    output = [title]
    output.extend(score_lines)
    if status:
        output.append("")
        output.append(status)

    return "\n".join(output)


def main():
    with sync_playwright() as p:
# Use your installed Chrome (modern headless mode avoids bot blocks)
        browser = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        #browser = p.chromium.launch(headless=True) #change to HEADED to True once verified
        page = browser.new_page(viewport={"width": 1280, "height": 800})

        page.goto(URL, wait_until="domcontentloaded")

        # Wait for the first live match link (already confirmed present on the page)
        match_link = page.locator("a[href*='/live-cricket-scores/']").first
        match_link.wait_for(state="visible", timeout=10000)
        #add some delay to ensure the page is fully loaded
        page.wait_for_timeout(2000)
        # Walk up from the link to the enclosing match card that holds the full score
        raw_card_text = match_link.evaluate(
            """(el) => {
                let node = el;
                for (let i = 0; i < 5; i++) {
                    if (!node.parentElement) break;
                    node = node.parentElement;
                    const lines = node.innerText.split('\\n').map(s => s.trim()).filter(Boolean);
                    if (lines.length >= 4) return node.innerText;
                }
                return node.innerText;
            }"""
        )

        print(format_match_output(raw_card_text))
        page.screenshot(path="score.png")
        print("\nsaved score.png")

        browser.close()


if __name__ == "__main__":
    main()