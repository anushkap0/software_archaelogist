from datetime import datetime
from git import Git
from app.core.config import limits

def read_history(root):
    """Newest-first non-merge commits. Renames appear as delete + add."""
    out = Git(str(root)).execute(
        ["git", "-c", "core.quotepath=false", "log", "--no-merges", "--no-renames", "--raw", "--numstat",
         f"--max-count={limits.max_commits}", "--format=%x01%H%x00%aE%x00%aN%x00%cI%x00%s"],
        kill_after_timeout=limits.git_timeout_s, stdout_as_string=False).decode("utf-8", "replace")
    commits = []
    for block in out.split("\x01")[1:]:
        head, *rows = block.split("\n")
        sha, email, author, when, message = head.split("\0", 4)
        files = {}
        for row in filter(None, rows):
            parts = row.split("\t")
            if row.startswith(":"):
                files.setdefault(parts[-1], {})["change_type"] = parts[0].split()[-1][0]
            elif len(parts) == 3:
                add, rem, path = parts
                files.setdefault(path, {}).update(additions=int(add) if add.isdigit() else 0,
                                                  deletions=int(rem) if rem.isdigit() else 0)
        commits.append(dict(sha=sha, email=email.lower()[:320], name=author[:255], message=message,
                            committed_at=datetime.fromisoformat(when.replace("Z", "+00:00")), files=files))
    return commits
