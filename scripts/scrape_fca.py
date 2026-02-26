"""Fetch FCA handbook from web.archive.org cached versions."""
import time, requests
from bs4 import BeautifulSoup
from pathlib import Path

# Wayback Machine cached versions (these are server-rendered snapshots)
PAGES = [
    ("PRIN 1.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/PRIN/1/1.html"),
    ("PRIN 1.2", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/PRIN/1/2.html"),
    ("PRIN 2.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/PRIN/2/1.html"),
    ("SYSC 2.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/SYSC/2/1.html"),
    ("SYSC 3.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/SYSC/3/1.html"),
    ("SYSC 3.2", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/SYSC/3/2.html"),
    ("SYSC 4.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/SYSC/4/1.html"),
    ("SYSC 6.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/SYSC/6/1.html"),
    ("COBS 2.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/COBS/2/1.html"),
    ("COBS 3.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/COBS/3/1.html"),
    ("COBS 4.2", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/COBS/4/2.html"),
    ("COBS 6.1", "https://web.archive.org/web/2023/https://www.handbook.fca.org.uk/handbook/COBS/6/1.html"),
]

def fetch(title, url):
    try:
        resp = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
    except Exception as e:
        return None
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup.find_all(["script","style","nav","header","footer"]):
        tag.decompose()
    body = soup.find("body")
    if not body: return None
    lines = [l.strip() for l in body.get_text(separator="\n").split("\n") if len(l.strip()) > 15]
    return "\n".join(lines) if len(lines) > 5 else None

def main():
    Path("data").mkdir(exist_ok=True)
    all_text = ["FCA HANDBOOK - KEY REGULATORY SECTIONS\n","="*60+"\n"]
    ok = 0
    for title, url in PAGES:
        print(f"  {title}...", end=" ")
        text = fetch(title, url)
        if text and len(text) > 200:
            all_text.append(f"\nSection: {title}\n{'-'*40}\n{text}\n")
            ok += 1
            print(f"OK ({len(text):,} chars)")
        else:
            print("SKIP")
        time.sleep(1)
    
    if ok == 0:
        print("\nWayback didn't work either. Using FCA API instead...")
        # Fallback: FCA has a search API
        try:
            r = requests.get("https://www.handbook.fca.org.uk/api/search?query=principles+for+businesses&type=provision", timeout=15)
            if r.ok:
                all_text.append(r.text[:50000])
        except:
            pass
    
    Path("data/fca_handbook.txt").write_text("\n".join(all_text), encoding="utf-8")
    sz = Path("data/fca_handbook.txt").stat().st_size
    print(f"\nDone! data/fca_handbook.txt ({sz:,} bytes) — {ok} sections scraped")

if __name__ == "__main__":
    main()
