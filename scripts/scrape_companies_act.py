import time, requests
from bs4 import BeautifulSoup
from pathlib import Path

BASE = "https://www.legislation.gov.uk"
PARTS = {
    "Part 10 - Directors": ["/ukpga/2006/46/part/10/chapter/1", "/ukpga/2006/46/part/10/chapter/2", "/ukpga/2006/46/part/10/chapter/3", "/ukpga/2006/46/part/10/chapter/4"],
    "Part 13 - Resolutions and Meetings": ["/ukpga/2006/46/part/13/chapter/1", "/ukpga/2006/46/part/13/chapter/2", "/ukpga/2006/46/part/13/chapter/3"],
    "Part 15 - Accounts and Reports": ["/ukpga/2006/46/part/15/chapter/1", "/ukpga/2006/46/part/15/chapter/2", "/ukpga/2006/46/part/15/chapter/4"],
}

def fetch_section(path):
    url = f"{BASE}{path}"
    try:
        resp = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0 (educational project)"})
        resp.raise_for_status()
    except Exception as e:
        print(f"  Failed: {path} — {e}")
        return None
    soup = BeautifulSoup(resp.text, "html.parser")
    content = soup.find("div", {"id": "viewLegSnippet"}) or soup.find("div", {"id": "content"}) or soup.find("main")
    if not content:
        content = soup.find("body")
    if not content:
        return None
    for tag in content.find_all(["nav", "script", "style", "footer", "header", "aside"]):
        tag.decompose()
    lines = [l.strip() for l in content.get_text(separator="\n", strip=True).split("\n") if l.strip()]
    return "\n".join(lines)

def main():
    Path("data").mkdir(exist_ok=True)
    output = Path("data/companies_act.txt")
    print("Scraping Companies Act 2006...")
    all_text = ["COMPANIES ACT 2006\n", "=" * 60 + "\n"]
    for part_name, paths in PARTS.items():
        all_text.append(f"\n{'='*60}\nPart: {part_name}\n{'='*60}\n")
        for path in paths:
            print(f"  Fetching {path}...", end=" ")
            text = fetch_section(path)
            if text:
                all_text.append(f"\n{'-'*40}\n{part_name} — Chapter {path.split('/')[-1]}\n{'-'*40}\n")
                all_text.append(text)
                print(f"OK ({len(text):,} chars)")
            else:
                print("SKIP")
            time.sleep(1)
    output.write_text("\n".join(all_text), encoding="utf-8")
    print(f"\nDone! {output} ({output.stat().st_size:,} bytes)")

if __name__ == "__main__":
    main()
