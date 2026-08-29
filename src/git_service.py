# E:/git_gui/src/git_service.py
import subprocess
import os
from typing import Callable, List, Optional


class GitService:
    """Encapsulates all Git CLI subprocess calls."""
    
    def __init__(self, repo_dir: str, logger: Optional[Callable[[str], None]] = None):
        self.repo_dir = repo_dir
        self.logger = logger or (lambda msg: None)

    def set_repo_dir(self, repo_dir: str):
        self.repo_dir = repo_dir

    def run(self, args: List[str]) -> subprocess.CompletedProcess:
        """Executes a git command and logs stdout/stderr."""
        full_cmd = ["git"] + args
        self.logger(f"<b>$ git {' '.join(args)}</b>")

        try:
            result = subprocess.run(
                full_cmd,
                cwd=self.repo_dir,
                capture_output=True,
                text=True,
                encoding="utf-8"
            )
            if result.stdout:
                self.logger(result.stdout.strip())
            if result.stderr:
                self.logger(f"<span style='color: #f87171;'>{result.stderr.strip()}</span>")
            return result
        except Exception as e:
            self.logger(f"<span style='color: #ef4444;'>[Error]: {str(e)}</span>")
            return subprocess.CompletedProcess(args=full_cmd, returncode=1, stdout="", stderr=str(e))

    def get_current_branch(self) -> str:
        res = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=self.repo_dir, capture_output=True, text=True
        )
        return res.stdout.strip() or "Detached / No Repo"

    def get_branches(self) -> List[str]:
        res = subprocess.run(
            ["git", "branch", "--list"],
            cwd=self.repo_dir, capture_output=True, text=True
        )
        if res.returncode != 0 or not res.stdout:
            return []
        
        branches = []
        for line in res.stdout.splitlines():
            cleaned = line.strip().lstrip("* ").strip()
            if cleaned:
                branches.append(cleaned)
        return branches

    def get_status_short(self) -> List[str]:
        res = subprocess.run(
            ["git", "status", "--short"],
            cwd=self.repo_dir, capture_output=True, text=True
        )
        if res.returncode == 0 and res.stdout:
            return [line for line in res.stdout.splitlines() if line.strip()]
        return []

    def get_user_config(self) -> tuple[str, str]:
        name_res = subprocess.run(
            ["git", "config", "user.name"],
            cwd=self.repo_dir, capture_output=True, text=True
        )
        email_res = subprocess.run(
            ["git", "config", "user.email"],
            cwd=self.repo_dir, capture_output=True, text=True
        )
        name = name_res.stdout.strip() if name_res.returncode == 0 else ""
        email = email_res.stdout.strip() if email_res.returncode == 0 else ""
        return name, email