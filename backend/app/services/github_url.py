import re

_URL = re.compile(r"https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?")

def parse_github_url(url: str) -> tuple[str, str]:
    """Return (owner, repo) lower-cased, or raise ValueError. Only https github.com is accepted."""
    m = _URL.fullmatch(url.strip())
    if not m or m[2] in {".", ".."}:
        raise ValueError("Enter a URL like https://github.com/owner/repository")
    return m[1].lower(), m[2].lower()
