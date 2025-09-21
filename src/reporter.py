# reporter.py
import json
import os


def save_report(report: dict, filepath: str):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:  # <-- "w" overwrites
        json.dump(report, f, indent=2, ensure_ascii=False)
