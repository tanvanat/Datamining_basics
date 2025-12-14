import json
import re
import csv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

URL = "https://shopee.co.th/MELISSA-POSSESSION-FINAL-%E0%B8%A3%E0%B8%B8%E0%B9%88%E0%B8%99-33520-%E0%B8%A3%E0%B8%AD%E0%B8%87%E0%B9%80%E0%B8%97%E0%B9%89%E0%B8%B2%E0%B8%A3%E0%B8%B1%E0%B8%94%E0%B8%AA%E0%B9%89%E0%B8%99-i.441405696.25713044851?extraParams=%7B%22display_model_id%22%3A252611580689%2C%22model_selection_logic%22%3A3%7D&xptdk=f7352d1a-8a56-4868-8ec6-15d9303bc70a"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

# ===== XPaths ที่คุณให้มา =====
X_TITLE = r'//*[@id="sll2-normal-pdp-main"]/div/div/div/div[2]/section/section[2]/div/div[1]/h1'
X_PRICE = r'//*[@id="sll2-normal-pdp-main"]/div/div/div/div[2]/section/section[2]/div/div[3]/div[2]/section/div/div[1]'
X_SOLD  = r'//*[@id="sll2-normal-pdp-main"]/div/div/div/div[2]/section/section[2]/div/div[2]/div/div[1]'
X_MEDIA_VIDEO = r'//*[@id="sll2-normal-pdp-main"]/div/div/div/div[2]/section/section[1]/div[1]/div[1]/div/div/div[2]/video'

def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()

def parse_price_to_number(price_text: str):
    m = re.findall(r"[\d,]+(?:\.\d+)?", price_text)
    if not m:
        return None
    return float(m[0].replace(",", ""))

def parse_sold_to_number(sold_text: str):
    t = sold_text.replace(",", "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(k?)", t)
    if not m:
        return None
    num = float(m.group(1))
    if m.group(2) == "k":
        num *= 1000
    return int(num)

def convert_editthiscookie_to_playwright(cookies):
    """
    EditThisCookie fields:
      - expirationDate (float/int seconds)
      - sameSite: "unspecified"/"lax"/"strict"/"no_restriction"
    Playwright wants:
      - expires (int seconds) OR omit for session cookies
      - sameSite: "Lax"|"Strict"|"None"
    """
    out = []
    for c in cookies:
        # Skip weird entries without essentials
        if "name" not in c or "value" not in c or "domain" not in c or "path" not in c:
            continue

        same_site_raw = (c.get("sameSite") or "").lower()
        if same_site_raw in ("lax",):
            same_site = "Lax"
        elif same_site_raw in ("strict",):
            same_site = "Strict"
        elif same_site_raw in ("none", "no_restriction"):
            same_site = "None"
        else:
            # "unspecified" -> default to Lax
            same_site = "Lax"

        pw = {
            "name": c["name"],
            "value": c["value"],
            "domain": c["domain"],
            "path": c.get("path", "/"),
            "httpOnly": bool(c.get("httpOnly", False)),
            "secure": bool(c.get("secure", False)),
            "sameSite": same_site,
        }

        # expires: only add if not session cookie and has expirationDate
        if not c.get("session", False) and "expirationDate" in c:
            try:
                pw["expires"] = int(float(c["expirationDate"]))
            except Exception:
                pass

        out.append(pw)

    return out

def locator_text(page, xpath: str) -> str:
    loc = page.locator("xpath=" + xpath)
    if loc.count() == 0:
        return ""
    try:
        return clean_text(loc.first.inner_text(timeout=15000))
    except PlaywrightTimeoutError:
        return ""

def locator_attr_first(page, xpath: str, attr: str) -> str:
    loc = page.locator("xpath=" + xpath)
    if loc.count() == 0:
        return ""
    try:
        v = loc.first.get_attribute(attr, timeout=15000)
        return clean_text(v) if v else ""
    except PlaywrightTimeoutError:
        return ""

def main():
    # 1) load cookies.json (ของคุณ)
    with open("cookies.json", "r", encoding="utf-8") as f:
        raw_cookies = json.load(f)

    pw_cookies = convert_editthiscookie_to_playwright(raw_cookies)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,   # << สำคัญ: Shopee ชอบบล็อก headless
        )
        ctx = browser.new_context(
            user_agent=UA,
            locale="th-TH",
            timezone_id="Asia/Bangkok",
            viewport={"width": 1280, "height": 800},
        )

        # 2) ใส่ cookies ก่อนเข้าเว็บ
        ctx.add_cookies(pw_cookies)

        page = ctx.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)

        # 3) ทำให้เหมือนมนุษย์ขึ้นนิดนึง (ช่วยลด block)
        page.wait_for_timeout(2000)
        page.mouse.wheel(0, 600)
        page.wait_for_timeout(1500)

        # 4) รอ element หลัก (ถ้าไม่มา แปลว่ายังโดนบล็อก/DOM เปลี่ยน)
        try:
            page.wait_for_selector("xpath=" + X_TITLE, timeout=30000)
        except PlaywrightTimeoutError:
            # บันทึกหลักฐานไว้ดู
            page.screenshot(path="debug_after_cookies.png", full_page=True)
            html_content = page.content()
            with open("debug_after_cookies.html", "w", encoding="utf-8") as f:
                f.write(html_content)

            lower = html_content.lower()
            block_signals = ["captcha", "verify", "unusual traffic", "access denied", "blocked"]
            blocked = any(s in lower for s in block_signals)

            print("❌ Still blocked or selector not found.")
            print("blocked_suspected:", blocked)
            browser.close()
            return

        # 5) ดึงข้อมูลตาม XPath ที่คุณให้มา
        title = locator_text(page, X_TITLE)
        price_text = locator_text(page, X_PRICE)
        sold_text = locator_text(page, X_SOLD)

        # media: video src / source src / fallback img
        media_url = locator_attr_first(page, X_MEDIA_VIDEO, "src")
        if not media_url:
            media_url = locator_attr_first(page, X_MEDIA_VIDEO + "//source", "src")

        if not media_url:
            img_xpath = r'//*[@id="sll2-normal-pdp-main"]/div/div/div/div[2]/section/section[1]//img'
            media_url = locator_attr_first(page, img_xpath, "src") or locator_attr_first(page, img_xpath, "data-src")

        if media_url.startswith("//"):
            media_url = "https:" + media_url

        price_number = parse_price_to_number(price_text)
        sold_number = parse_sold_to_number(sold_text)

        result = {
            "title": title,
            "price_text": price_text,
            "price_number": price_number,
            "sold_text": sold_text,
            "sold_number": sold_number,
            "media_url": media_url,
            "url": URL,
        }

        # 6) save outputs
        with open("shopee_one_product.json", "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        headers = list(result.keys())
        with open("shopee_one_product.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=headers)
            w.writeheader()
            w.writerow(result)

        print("✅ SUCCESS:", result)

        browser.close()

if __name__ == "__main__":
    main()
