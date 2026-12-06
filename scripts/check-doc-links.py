#!/usr/bin/env python3
"""Check relative Markdown links in the repository documentation."""

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
missing = []
for document in [*root.glob("*.md"), *(root / "docs").rglob("*.md")]:
    content = re.sub(r"(?ms)^\x60{3}.*?^\x60{3}[^\n]*$", "", document.read_text())
    for target in re.findall(r"\]\(([^\s)]+)\)", content):
        url = urlsplit(target)
        if url.path and not (url.scheme or url.netloc):
            path = document.parent / unquote(url.path)
            if not path.exists():
                missing.append(f"{document.relative_to(root)}: {target}")
if missing:
    sys.exit("\n".join(missing))
