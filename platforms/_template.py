"""
Copy this file, rename it (for example meesho.py) and fill it in.
Files starting with "_" are ignored. Every other .py file in this folder
becomes a platform on the website automatically.
"""
NAME = "Meesho"        # shown on the website
COLOR = "#9b2f6b"      # optional badge colour
TIMEOUT = 45           # optional: seconds to wait for this platform


def search(query: str):
    """Return a list of products (dicts). `async def` also works."""
    # ---- Option A: your code returns a list ------------------------------
    # Put your scraper in backend/scripts/meesho_scraper.py, then:
    #
    #     import sys
    #     from pathlib import Path
    #     sys.path.append(str(Path(__file__).resolve().parent.parent))
    #     from scripts.meesho_scraper import scrape
    #     return scrape(query)
    #
    # ---- Option B: your script prints JSON -------------------------------
    # It must read the search words from sys.argv[1]. Then:
    #
    #     from app.runner import run_script
    #     return run_script("scripts/meesho_scraper.py", query, timeout=TIMEOUT)
    return []
