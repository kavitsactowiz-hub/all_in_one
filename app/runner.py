"""Run a stand-alone script that PRINTS its JSON instead of returning it."""
import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def parse_output(text):
    """Find the JSON in a script's output, even if it also prints log lines."""
    decoder = json.JSONDecoder()
    position = 0
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith(("[", "{")):
            try:
                value, _ = decoder.raw_decode(text, position + len(line) - len(stripped))
            except ValueError:
                pass
            else:
                if isinstance(value, dict) or all(isinstance(v, dict) for v in value):
                    return value
        position += len(line)
    raise ValueError("The script did not print any JSON")


def run_script(script, query, timeout=40):
    """Runs `python <script> "<query>"` and returns the JSON it prints.

    `script` is relative to the backend folder, e.g. "scripts/meesho.py".
    """
    path = BACKEND_DIR / script
    done = subprocess.run(
        [sys.executable, str(path), query],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        cwd=path.parent,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    if done.returncode != 0:
        raise RuntimeError(f"{script} failed:\n{done.stderr[-2000:]}")
    return parse_output(done.stdout)
