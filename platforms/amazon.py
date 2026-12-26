"""Amazon adapter. It shows sample data until you connect your script."""
import json
from pathlib import Path
from scripts import Amazon_scraper
NAME = "Amazon"
COLOR = "#a65f12"
# DEMO = True  # delete this line once your real script is connected


def search(query: str):
    # Replace these two lines with your script (see _template.py), e.g.:
    #     from app.runner import run_script
    #     return run_script("scripts/amazon_scraper.py", query)
    # sample = Path(__file__).resolve().parent.parent / "data" / "amazon_sample.json"
    return Amazon_scraper.get_search_result(query)
