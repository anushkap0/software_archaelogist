"""Incremental parsing: unchanged file contents are not parsed again. Clone and metrics still run in full."""
import hashlib, json, os
from pathlib import Path
from app.services import tree_sitter_service as ts

class ParseCache:
    def __init__(self, repo_id):
        self.path = Path(os.getenv("CACHE_DIR", "/tmp/archaeo-cache"), f"{repo_id}.json")
        try:
            self.old = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.old = {}
        self.new, self.hits = {}, 0

    def parse(self, path, source):
        key = f"v1:{Path(path).suffix.lower()}:{hashlib.sha256(source).hexdigest()}"
        value = self.old.get(key)
        if value:
            self.hits += 1
        else:
            value = [ts.extract_imports(path, source), ts.structure(path, source)]
        self.new[key] = value
        return value

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.new))
