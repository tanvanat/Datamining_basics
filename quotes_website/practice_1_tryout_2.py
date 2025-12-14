import requests
from lxml import html
import json
import csv
import re

QUOTES_URL = "https://quotes.toscrape.com/"
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0'

def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()

def main():
    # 1) ดึงหน้า quotes
    r = requests.get(QUOTES_URL, headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    tree = html.fromstring(r.text)

    # XPath #1: title
    page_title = clean_text(tree.xpath("//title/text()")[0])

    # quote blocks
    quote_nodes = tree.xpath("//div[@class='quote']")
    results = []

    for q in quote_nodes:
        # XPath #2: quote text
        quote_text = clean_text(q.xpath(".//span[@class='text']/text()")[0])

        # XPath #3: quote by (author)
        quote_by = clean_text(q.xpath(".//small[@class='author']/text()")[0])

        # XPath #4: tags
        tags = [clean_text(t) for t in q.xpath(".//div[@class='tags']/a[@class='tag']/text()")]

        results.append({
            "title": page_title,
            "quote": quote_text,
            "quote_by": quote_by,
            "tags": tags,
            "user_agent_sent": UA,
            "url": QUOTES_URL
        })

    print("Page title:", page_title)
    print("User-Agent sent:", UA)
    print("Total quotes:", len(results))
    if results:
        print("First row sample:", results[0])

    # Save JSON
    with open("quotes_4fields.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # Save CSV
    with open("quotes_4fields.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["title", "quote", "quote_by", "tags",
                        "user_agent_sent", "user_agent_seen_by_server", "url"]
        )
        writer.writeheader()
        for row in results:
            row2 = dict(row)
            row2["tags"] = ", ".join(row2["tags"])
            writer.writerow(row2)

if __name__ == "__main__":
    main()
