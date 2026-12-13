"""MkDocs hook: load course.yml and fill generated sections of pages.

- Exposes course details to templates as config.extra.course / .modules / .course_theme.
- Replaces <!-- course:announcements --> with the latest entries in announcements.md.
- Replaces <!-- course:lectures --> on a module page with that module's lectures.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from markdown.extensions.toc import slugify
from mkdocs.exceptions import PluginError

STATUS_LABELS = {"done": "Completed", "current": "Now teaching", "upcoming": "Coming up"}
REQUIRED = ("name", "code", "semester", "academic_year", "instructor", "organization", "repository")
ANNOUNCEMENT_LIMIT = 3


def on_config(config):
    path = Path(config.config_file_path).parent / "course.yml"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError as exc:
        raise PluginError(f"course.yml not found next to mkdocs.yml ({path})") from exc

    course = data.get("course") or {}
    missing = [key for key in REQUIRED if not course.get(key)]
    if missing:
        raise PluginError(f"course.yml is missing: {', '.join(missing)}")

    modules = []
    for entry in data.get("modules") or []:
        number = int(entry["number"])
        status = entry.get("status") or "upcoming"
        if status not in STATUS_LABELS:
            raise PluginError(
                f"course.yml module {number}: status must be one of {', '.join(STATUS_LABELS)}"
            )
        modules.append(
            {
                "number": number,
                "title": entry.get("title") or None,
                "status": status,
                "status_label": STATUS_LABELS[status],
                "path": f"module-{number:02d}/",
            }
        )

    config.extra["course"] = course
    config.extra["modules"] = modules
    config.extra["course_theme"] = data.get("theme") or {}
    return config


def on_page_markdown(markdown, page, config, files):
    if "<!-- course:announcements -->" in markdown:
        markdown = markdown.replace(
            "<!-- course:announcements -->", _announcement_list(config, page)
        )
    if "<!-- course:lectures -->" in markdown:
        markdown = markdown.replace("<!-- course:lectures -->", _lecture_list(page, files))
    return markdown


def _announcement_list(config, page) -> str:
    source = Path(config.docs_dir) / "announcements.md"
    if not source.exists():
        return "No announcements yet."
    text = source.read_text(encoding="utf-8")
    # Strip HTML comments so instructions in the file are never listed.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    entries = []
    for block in re.split(r"(?m)^## ", text)[1:]:
        title, _, body = block.partition("\n")
        title = title.strip()
        posted = re.search(r"(?m)^\*Posted (.+?)\*\s*$", body)
        entries.append((title, posted.group(1) if posted else None))
    if not entries:
        return "No announcements yet."

    prefix = "../" * page.file.src_uri.count("/")
    lines = []
    for title, posted in entries[:ANNOUNCEMENT_LIMIT]:
        date = f' <span class="course-date">{posted}</span>' if posted else ""
        lines.append(f"- [{title}]({prefix}announcements.md#{slugify(title, '-')}){date}")
    return "\n".join(lines)


def _lecture_list(page, files) -> str:
    folder = page.file.src_uri.rsplit("/", 1)[0] + "/"
    lectures = sorted(
        (f for f in files.documentation_pages()
         if f.src_uri.startswith(folder) and re.fullmatch(r"lecture-\d+", f.name)),
        key=lambda f: f.src_uri,
    )
    if not lectures:
        return "_Lecture notes for this module appear here as they are published._"
    lines = []
    for f in lectures:
        lines.append(f"1. [{_first_heading(Path(f.abs_src_path)) or f.name}]({f.name}.md)")
    return "\n".join(lines)


def _first_heading(path: Path) -> str | None:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None
