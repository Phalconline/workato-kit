"""The shapes of a secret: token formats that no file, commit message or text may hold.

Shared by scripts/check_secrets.py and scripts/check_leaks.py. A caller learns the kind of a
token, never its text.
"""

import re

PATTERNS = {
    "Slack token": re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    "Slack webhook": re.compile(r"hooks\.slack\.com/services/[A-Z0-9/]{10,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}"),
    "bearer token": re.compile(r"(?i:bearer)\s+[A-Za-z0-9._-]{25,}"),
    # A webhook address starts a recipe without any credential: it is a secret of its own.
    "Workato webhook address": re.compile(
        r"webhooks\.(?:[a-z]+\.)?workato(?:app)?\.(?:com|cn)/webhooks/rest/[0-9A-Fa-f-]{20,}"
    ),
    "secret assigned in text": re.compile(
        r"(?i)\b(?:token|secret|api[_-]?key|password)\b[\"']?\s*[:=]\s*[\"']?"
        r"(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{20,}"
    ),
    "Workato API token": re.compile(r"\bwrk[A-Za-z0-9]*_[A-Za-z0-9_-]{30,}"),
    "API key (sk-)": re.compile(r"(?<![A-Za-z0-9-])sk-[A-Za-z0-9_-]{32,}"),
}


def kinds(line: str) -> list[str]:
    """Return the kind of every token-shaped string in a line."""
    return [kind for kind, pattern in PATTERNS.items() if pattern.search(line)]
