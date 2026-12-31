import os, subprocess
from pathlib import Path
from app.core.config import limits

SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "env", "__pycache__", "dist", "build", "target", "vendor", ".next", "coverage"}
LANGS = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript",
         ".tsx": "TypeScript", ".java": "Java", ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".hpp": "C++", ".h": "C++",
         ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".php": "PHP", ".c": "C", ".cs": "C#"}
DEPENDENCY = {"package.json", "requirements.txt", "pyproject.toml", "pom.xml", "build.gradle", "go.mod", "cargo.toml", "cmakelists.txt"}
GENERATED = (".min.js", ".min.css", "-lock.json", ".lock", "_pb2.py", ".pb.go", ".map", "pnpm-lock.yaml")

def clone(owner, name, dest):
    """Clone without running repository code: no submodules, no symlinks, no prompts."""
    subprocess.run(["git", "-c", "core.symlinks=false", "clone", "--single-branch", "--no-tags", "--quiet",
                    f"https://github.com/{owner}/{name}.git", str(dest)],
                   check=True, capture_output=True, timeout=limits.git_timeout_s,
                   env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"})

def classify(path: str):
    p = Path(path.lower())
    lang = LANGS.get(p.suffix)
    if p.name in DEPENDENCY:
        return "dependency", lang
    if lang and ({"test", "tests", "__tests__"} & set(p.parts[:-1]) or p.name.startswith("test_")
                 or p.stem.endswith(("_test", ".test", ".spec")) or Path(path).stem.endswith("Test")):
        return "test", lang
    if p.suffix in {".md", ".rst", ".txt"}:
        return "docs", lang
    if p.suffix in {".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".xml"}:
        return "config", lang
    return ("source" if lang else "other"), lang

def scan(root: Path):
    found = []
    for folder, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for n in sorted(names):
            full = Path(folder, n)
            if full.is_symlink() or n.lower().endswith(GENERATED) or full.stat().st_size > limits.max_file_kb * 1024:
                continue
            data = full.read_bytes()
            if b"\0" in data[:8000]:
                continue
            rel = full.relative_to(root).as_posix()
            kind, lang = classify(rel)
            found.append(dict(path=rel, kind=kind, language=lang, size_bytes=len(data),
                              lines=len(data.splitlines())))
            if len(found) > limits.max_files:
                raise ValueError(f"Repository has more than {limits.max_files} files")
    return found
