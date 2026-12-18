from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.goto("https://online-news-popularity-analytics.vercel.app", wait_until="networkidle")
    page.wait_for_selector("#kpis .value", timeout=60000)
    before = page.locator("#kpis .value").first.inner_text()
    page.select_option("#channel", "Social Media")
    page.wait_for_timeout(800)
    print(page.title())
    print("before", before, "social", page.locator("#kpis .value").first.inner_text())
    print("errors", errors)
    browser.close()
