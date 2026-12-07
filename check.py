"""Compare output.csv with the expected answers, cell by cell."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def read(name):
    with open(ROOT / name, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


expected, output = read("expected.csv"), read("output.csv")
if len(expected) != len(output):
    sys.exit(f"Expected {len(expected)} rows, got {len(output)}")

total = errors = 0
for want, got in zip(expected, output):
    for field in want:
        total += 1
        if want[field] != got[field]:
            errors += 1
            print(f"{want['name']}, {field}: expected {want[field]!r}, got {got[field]!r}")

print(f"{total - errors}/{total} cells correct")
sys.exit(errors > 0)
