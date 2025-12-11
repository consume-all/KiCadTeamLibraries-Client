from __future__ import annotations

from pathlib import Path

from git import Repo, GitCommandError

from ....domain.kicad_ids import KiCadLibAndPartId
from ...kicad.auto_save_router import get_symbol_lib_path, get_footprint_file_path
from .auto_commit_message import CommitMessage

class AutoGitRunnerError(RuntimeError):
    def __init__(self, stage: str, message: str) -> None:
        full = "AutoGitRunner {0} failed: {1}".format(stage, message)
        super(AutoGitRunnerError, self).__init__(full)
        self._stage = stage
        self._message = message

class AutoPushRunner:
    def __init__(self, repo_root: Path, remote_name: str = "origin") -> None:
        if not isinstance(repo_root, Path):
            raise ValueError("'repo_root' must be of type 'pathlib.Path'.")
        if not repo_root.is_dir():
            raise ValueError("'repo_root' must be an existing local directory.")
        if not remote_name or not remote_name.strip():
            raise ValueError("'remote_name' must not be empty.")
        self._repo_root = repo_root
        self._remote_name = remote_name

        try:
            self._repo = Repo(str(repo_root))
        except Exception as ex:
            raise AutoGitRunnerError("init", "Failed to open git repository at {0}: {1}".format(repo_root, ex))
    
    def run(self, commit_message: CommitMessage) -> None:
        if not isinstance(commit_message, CommitMessage):
            raise ValueError("'commit_message' must be of type CommitMessage.")
        if not commit_message.kind.strip() or not commit_message.full_part_id.strip():
            raise ValueError("'commit_message.kind' and 'full_part_id' must not be empty.")
        
        if commit_message.mode == "Deleted":
            raise AutoGitRunnerError("run", "Deleted mode is not yet supported.")
        
        file_path = self._resolve_file_path(commit_message)

        self._pull()
        self._add_and_commit(file_path, commit_message)
        self._push()
    


    def _resolve_file_path(self, commit_message: CommitMessage) -> Path:
        try:
            lib_and_part = KiCadLibAndPartId.from_string(commit_message.full_part_id)
        except Exception as ex:
            raise AutoGitRunnerError("resolve_path", "Invalid full_part_id '{0}'. Inner Exception: {1}".format(commit_message.full_part_id, ex))

        if commit_message.kind == "Symbol":
            path = get_symbol_lib_path(self._repo_root, lib_and_part.library)
        elif commit_message.kind == "Footprint":
            path = get_footprint_file_path(self._repo_root, lib_and_part)
        else:
            raise AutoGitRunnerError("resolve_path", "Unsupported 'commit_message.kind': '{0}'. Part: {1}".format(commit_message.kind, lib_and_part.string))
        
        if not isinstance(path, Path) or not path.exists():
            raise AutoGitRunnerError("resolve_path", "Resolved path file does not exist for {0}-{1}".format(commit_message.kind, lib_and_part.string))
        
        return path
    
    def _pull(self) -> None:
        try:
            remote = self._repo.remote(self._remote_name)
        except ValueError as ex:
            raise AutoGitRunnerError("pull", "Remote '{0}' not found: {1}".format(self._remote_name, ex))
        
        try:
            remote.pull()
        except GitCommandError as ex:
            raise AutoGitRunnerError("pull", "Git pull failed: {0}".format(ex))
        except Exception as ex:
            raise AutoGitRunnerError("pull", "Unexpected error: {0}".format(ex))
    
    def _add_and_commit(self, file_path: Path, commit_message: CommitMessage) -> None:
        try:
            self._repo.index.add(str(file_path))
        except Exception as e:
            raise AutoGitRunnerError("add", "Add failed: {0}".format(e))
        
        try:
            self._repo.index.commit(commit_message.text)
        except Exception as e:
            raise AutoGitRunnerError("commit", "Commit failed: {0}".format(e))

    def _push(self) -> None:
        try:
            remote = self._repo.remote(self._remote_name)
        except ValueError as e:
            raise AutoGitRunnerError("push", "Remote '{0}' not found: {1}".format(self._remote_name, e))
        
        try:
            remote.push()
        except GitCommandError as e:
            raise AutoGitRunnerError("push", "Git push failed: {0}".format(e))
        except Exception as e:
            raise AutoGitRunnerError("push", "Git push failed: {0}".format(e))
