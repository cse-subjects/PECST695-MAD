#!/usr/bin/env python3
"""Check this course repository before publishing.

Fails (exit 1) on:
  - course.yml missing or incomplete
  - files that look like private academic records or secrets
  - text that looks like an access token
  - lecture pages without a top-level heading
  - module folders that course.yml does not list (or the reverse)

Reports (does not fail) the number of "To be confirmed" placeholders left.

Usage: python scripts/validate.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

REQUIRED_COURSE_KEYS = (
    "name", "code", "semester", "academic_year", "instructor", "organization", "repository",
)
PRIVATE_NAME = re.compile(
    r"(roster|students?\.(csv|xlsx?)|marks|grades|answer[-_ ]?key|solutions?|"
    r"teacher[-_ ]?script|faculty[-_ ]?notes|confidential)",
    re.I,
)
PRIVATE_EXT = {".csv", ".xlsx", ".xls", ".env", ".pem", ".key"}
TOKEN = re.compile(r"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|gho_[A-Za-z0-9]{30,})")
TEXT_EXT = {".md", ".yml", ".yaml", ".py", ".txt", ".html", ".css", ".js", ".json", ".toml"}
SKIP_DIRS = {".git", ".venv", "venv", "site", "__pycache__", ".cache"}


def tracked_files():
    for path in ROOT.rglob("*"):
        if path.is_file() and not SKIP_DIRS.intersection(path.relative_to(ROOT).parts):
            yield path


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    # course.yml
    try:
        data = yaml.safe_load((ROOT / "course.yml").read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        errors.append("course.yml is missing.")
        data = {}
    except yaml.YAMLError as exc:
        errors.append(f"course.yml is not valid YAML: {exc}")
        data = {}
    course = data.get("course") or {}
    for key in REQUIRED_COURSE_KEYS:
        if not course.get(key):
            errors.append(f"course.yml: course.{key} is empty.")

    # modules in course.yml match docs/module-NN folders
    listed = {int(m["number"]) for m in data.get("modules") or []}
    present = {
        int(p.name.split("-")[1])
        for p in DOCS.glob("module-*")
        if p.is_dir() and re.fullmatch(r"module-\d{2}", p.name)
    }
    for n in sorted(listed - present):
        errors.append(f"course.yml lists module {n}, but docs/module-{n:02d}/ does not exist.")
    for n in sorted(present - listed):
        errors.append(f"docs/module-{n:02d}/ exists, but course.yml does not list module {n}.")

    # private files and secrets
    placeholders = 0
    for path in tracked_files():
        rel = path.relative_to(ROOT)
        if rel.parts[0] in {"templates", "scripts", ".github"} and path.suffix in TEXT_EXT:
            pass
        elif path.suffix.lower() in PRIVATE_EXT or PRIVATE_NAME.search(path.name):
            errors.append(f"{rel}: looks like a private record or secret. Keep it in faculty-private/.")
        if path.suffix in TEXT_EXT:
            text = path.read_text(encoding="utf-8", errors="replace")
            if TOKEN.search(text):
                errors.append(f"{rel}: contains what looks like a GitHub token. Remove it and revoke the token.")
            if path.is_relative_to(DOCS):
                placeholders += text.count("To be confirmed")

    # lecture pages
    for lecture in sorted(DOCS.glob("module-*/lecture-*.md")):
        text = lecture.read_text(encoding="utf-8")
        if not re.search(r"(?m)^# \S", text):
            errors.append(f"{lecture.relative_to(ROOT)}: needs a '# Lecture N: Title' heading.")

    for message in warnings:
        print(f"warning: {message}")
    if placeholders:
        print(f"note: {placeholders} 'To be confirmed' placeholder(s) remain in docs/.")
    if errors:
        for message in errors:
            print(f"error: {message}")
        print(f"\n{len(errors)} problem(s) found.")
        return 1
    print("Course files look good.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
