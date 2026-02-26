import time, requests
from bs4 import BeautifulSoup
from pathlib import Path

BASE_URL = "https://gdpr-info.eu"

def fetch_article(num):
    url = f"{BASE_URL}/art-{num}-gdpr/"
    try:
        resp = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0 (educational project)"})
        resp.raise_for_status()
    except Exception as e:
        print(f"  Failed Article {num}: {e}")
        return None
    soup = BeautifulSoup(resp.text, "html.parser")
    title_el = soup.find("h1", class_="entry-title") or soup.find("h1")
    title = title_el.get_text(strip=True) if title_el else f"Article {num}"
    content_el = soup.find("div", class_="entry-content")
    if not content_el:
        return None
    for tag in content_el.find_all(["div", "nav", "aside", "script", "style"]):
        tag.decompose()
    text = content_el.get_text(separator="\n", strip=True)
    return f"Article {num} - {title}\n\n{text}"

def main():
    Path("data").mkdir(exist_ok=True)
    output = Path("data/gdpr.txt")
    print("Scraping GDPR articles...")
    all_text = ["GENERAL DATA PROTECTION REGULATION (GDPR)\n", "=" * 60 + "\n"]
    for num in range(1, 100):
        print(f"  Article {num}/99...", end=" ")
        text = fetch_article(num)
        if text:
            all_text.append(text)
            all_text.append("\n" + "-" * 40 + "\n")
            print("OK")
        else:
            print("SKIP")
        time.sleep(0.5)
    output.write_text("\n".join(all_text), encoding="utf-8")
    print(f"\nDone! {output} ({output.stat().st_size:,} bytes)")

if __name__ == "__main__":
    main()
