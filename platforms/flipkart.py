"""Flipkart adapter. It shows sample data until you connect your script."""
import json
from pathlib import Path
from scripts import Flipkart_scraper

NAME = "Flipkart"
COLOR = "#2459b8"
# DEMO = True  # delete this line once your real script is connected


def search(query: str):
    # Replace these two lines with your script (see _template.py), e.g.:
    #     from app.runner import run_script
    #     return run_script("scripts/flipkart_scraper.py", query)
    # sample = Path(__file__).resolve().parent.parent / "data" / "flipkart_sample.json"
    return Flipkart_scraper.get_search_result(query)
