"""Download UK regulatory documents for ingestion.

Downloads publicly available regulatory texts from official UK sources.
These are Crown Copyright / Open Government Licence documents.

Usage:
    python -m scripts.download_data
"""

import os

INSTRUCTIONS = """
╔══════════════════════════════════════════════════════════════════╗
║                 UK Regulatory Document Setup                     ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  Place the following .txt files in the data/ directory:          ║
║                                                                  ║
║  1. data/gdpr.txt                                                ║
║     Source: UK GDPR (retained EU law)                            ║
║     URL: https://www.legislation.gov.uk/eur/2016/679/contents    ║
║     → Copy the full text of the regulation                       ║
║                                                                  ║
║  2. data/fca_handbook.txt                                        ║
║     Source: FCA Handbook (key sections)                           ║
║     URL: https://www.handbook.fca.org.uk/                        ║
║     → Focus on PRIN, COBS, and SYSC sections                    ║
║                                                                  ║
║  3. data/companies_act.txt                                       ║
║     Source: Companies Act 2006                                   ║
║     URL: https://www.legislation.gov.uk/ukpga/2006/46/contents   ║
║     → Focus on Parts 10 (Directors), 13 (Resolutions),          ║
║       and 15 (Accounts & Reports)                                ║
║                                                                  ║
║  All documents are available under Open Government Licence.      ║
║                                                                  ║
║  TIP: For a quick start, copy-paste the key sections rather     ║
║  than the entire Acts. The chunker handles section detection     ║
║  automatically.                                                  ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""


def main():
    os.makedirs("data", exist_ok=True)
    print(INSTRUCTIONS)
    
    # Check which files exist
    files = {
        "data/gdpr.txt": "GDPR (UK)",
        "data/fca_handbook.txt": "FCA Handbook",
        "data/companies_act.txt": "Companies Act 2006",
    }
    
    for path, name in files.items():
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"  ✓ {name}: {path} ({size:,} bytes)")
        else:
            print(f"  ✗ {name}: {path} (not found)")
    
    print()


if __name__ == "__main__":
    main()
