from __future__ import annotations

from pathlib import Path
from typing import Optional

try:
    from git import Repo # type: ignore
except ImportError: # pragma: no cover
    Repo = None # type: ignore

def get_latest_commit_msg_for_key(
    repo_root: Path,
    part_key: str,
    max_commits: int = 100000
) -> str | None:
    if not isinstance(repo_root, Path):
        repo_root = Path(repo_root)
    if not repo_root.is_dir():
        raise ValueError("Invalid repo_root: {0}".format(repo_root))
    
    clean_key = part_key.strip()

    if not clean_key:
        raise ValueError("'part_key' must not be empty.")
    
    if Repo is None:
        raise RuntimeError("GitPython is not installed; cannot inspect commit history in {!r}".format(repo_root))
    
    try:
        repo = Repo(str(repo_root))
    except Exception as ex:
        raise RuntimeError("Failed to open Git repository at {0}: {1}".format(repo_root, ex))
    
    try:
        for commit in repo.iter_commits(max_count = max_commits):
            msg = str(commit.message or "")
            if clean_key in msg:
                return msg
    except Exception as ex:
        raise RuntimeError("Error while iterating commits in {0}: {1}".format(repo_root, ex))
    
    return None
