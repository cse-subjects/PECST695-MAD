#!/usr/bin/env python3
"""Create a new lecture page from templates/lecture.md.

Examples:
  python scripts/new-lecture.py --module 1 --title "Activity lifecycle"
  python scripts/new-lecture.py --module 1 --lecture 3 --title "Intents"

Without --lecture, the next free number in the module is used.
An existing lecture is never overwritten.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "lecture.md"


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a new lecture page.")
    parser.add_argument("--module", "-m", type=int, required=True, help="module number, e.g. 1")
    parser.add_argument("--lecture", "-l", type=int, help="lecture number (default: next free)")
    parser.add_argument("--title", "-t", default="Title", help="lecture title")
    parser.add_argument("--date", "-d", default=dt.date.today().isoformat(),
                        help="lecture date, YYYY-MM-DD (default: today)")
    args = parser.parse_args()

    module_dir = ROOT / "docs" / f"module-{args.module:02d}"
    if not module_dir.is_dir():
        print(f"error: {module_dir.relative_to(ROOT)}/ does not exist. "
              f"Check the module number, or add the module to course.yml first.")
        return 1

    existing = sorted(
        int(m.group(1))
        for p in module_dir.glob("lecture-*.md")
        if (m := re.fullmatch(r"lecture-(\d+)\.md", p.name))
    )
    number = args.lecture or (existing[-1] + 1 if existing else 1)
    target = module_dir / f"lecture-{number:02d}.md"
    if target.exists():
        print(f"error: {target.relative_to(ROOT)} already exists. Nothing was changed.")
        return 1

    text = TEMPLATE.read_text(encoding="utf-8")
    for key, value in {
        "module": str(args.module),
        "lecture": str(number),
        "lecture_nn": f"{number:02d}",
        "title": args.title,
        "date": args.date,
    }.items():
        text = text.replace("{{" + key + "}}", value)
    target.write_text(text, encoding="utf-8")

    print(f"Created {target.relative_to(ROOT)}")
    print(f"  Slides and PDFs go in {module_dir.relative_to(ROOT)}/files/")
    print(f"  Code examples go in   {module_dir.relative_to(ROOT)}/examples/")
    print("  The lecture is added to the module page and sidebar automatically.")
    print("  Preview with: mkdocs serve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
