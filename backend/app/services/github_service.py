import time
import httpx
from app.core.config import limits

class GitHubError(Exception):
    pass

def _get(client, path, sleep=time.sleep, attempts=4):
    for n in range(attempts):
        try:
            r = client.get(path)
        except httpx.TransportError:
            r = None
        if r is not None:
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                raise GitHubError("Repository not found or private")
            limited = r.status_code == 429 or (r.status_code == 403 and (
                r.headers.get("x-ratelimit-remaining") == "0" or "retry-after" in r.headers))
            if not limited and r.status_code < 500:
                raise GitHubError(f"GitHub returned HTTP {r.status_code}")
            if limited:
                wait = float(r.headers.get("retry-after") or
                             float(r.headers.get("x-ratelimit-reset", 0)) - time.time())
                if wait > 60 or n == attempts - 1:
                    raise GitHubError("GitHub rate limit reached; set GITHUB_TOKEN or retry later")
                sleep(max(wait, 1))
                continue
        if n < attempts - 1:
            sleep(2 ** n)
    raise GitHubError("GitHub is unreachable")

def make_client():
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "software-archaeologist"}
    if limits.github_token:
        headers["Authorization"] = f"Bearer {limits.github_token}"
    return httpx.Client(base_url="https://api.github.com", headers=headers, timeout=20, follow_redirects=True)

def fetch_repository(owner, name):
    with make_client() as c:
        meta = _get(c, f"/repos/{owner}/{name}")
        if meta.get("private"):
            raise GitHubError("Only public repositories are supported")
        if meta["size"] > limits.max_repo_mb * 1024:
            raise GitHubError(f"Repository exceeds the {limits.max_repo_mb} MB limit")
        meta["language_bytes"] = _get(c, f"/repos/{owner}/{name}/languages")
    return meta
