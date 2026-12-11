import os, sys
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8000"
HEADLESS = "--headless" in sys.argv
os.makedirs("evidence", exist_ok=True)
results = []


def check(name, ok):
    results.append((name, bool(ok)))
    print(("PASS" if ok else "FAIL"), "-", name)


def has_msg(page, text):
    try:
        page.locator(".api-msg", has_text=text).wait_for(timeout=4000)
        return True
    except Exception:
        return False


def fill_form(page, section, values):
    boxes = page.locator(f"{section} input:not([type=submit]), {section} textarea")
    for i, v in enumerate(values):
        boxes.nth(i).fill(v)


def workflow_login(page):
    print("\nWorkflow 1: Login")
    page.goto(BASE + "/login.html", wait_until="domcontentloaded")
    fill_form(page, "section.login", ["test@example.com", "abc"])
    page.click("section.login input[type=submit]")
    check("W1-1 Wrong password -> 'Invalid email or password'", has_msg(page, "Invalid email or password"))
    page.screenshot(path="evidence/EV-21_login_invalid.png")

    fill_form(page, "section.login", ["test@example.com", "Test@1234"])
    page.click("section.login input[type=submit]")
    check("W1-2 Valid credentials -> 'Login successful'", has_msg(page, "Login successful"))
    page.screenshot(path="evidence/EV-22_login_valid.png")


def workflow_order(page):
    print("\nWorkflow 2: Order")
    page.goto(BASE + "/order.html", wait_until="domcontentloaded")
    fill_form(page, "section.order", ["Ali Khan", "abcdefghij", "ali@test.com", "House 5 Khairpur"])
    page.click("section.order input[type=submit]")
    check("W2-1 Phone with letters -> 'Phone: 10-15 digits only'", has_msg(page, "10-15 digits"))
    page.screenshot(path="evidence/EV-23_order_invalid_phone.png")

    fill_form(page, "section.order", ["Ali Khan", "03001234567", "ali@test.com", "House 5 Khairpur"])
    page.click("section.order input[type=submit]")
    check("W2-2 Valid order -> 'Order confirmed'", has_msg(page, "Order confirmed"))
    page.screenshot(path="evidence/EV-24_order_valid.png")


with sync_playwright() as p:
    browser = p.chromium.launch(headless=HEADLESS, slow_mo=0 if HEADLESS else 800)
    page = browser.new_page()
    workflow_login(page)
    workflow_order(page)
    browser.close()

passed = sum(ok for _, ok in results)
print(f"\nResult: {passed}/{len(results)} checks passed")
sys.exit(0 if passed == len(results) else 1)