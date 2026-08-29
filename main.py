import sys
import os
import subprocess
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QPushButton, QTextEdit, QLineEdit, 
    QLabel, QFileDialog, QListWidget, QSplitter, QGroupBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

class GitGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.repo_dir = os.getcwd()  # Default to current directory
        self.init_ui()
        self.refresh_status()

    def run_git(self, args):
        """Runs a git command and prints output to the console pane."""
        full_cmd = ["git"] + args
        self.log(f"$ git {' '.join(args)}")
        
        try:
            result = subprocess.run(
                full_cmd, 
                cwd=self.repo_dir, 
                capture_output=True, 
                text=True, 
                encoding="utf-8"
            )
            if result.stdout:
                self.log(result.stdout.strip())
            if result.stderr:
                self.log(f"[stderr] {result.stderr.strip()}")
            return result
        except Exception as e:
            self.log(f"[Error]: {str(e)}")
            return None

    def log(self, text):
        """Appends output to the log viewer."""
        self.log_viewer.append(text)
        # Auto-scroll to bottom
        self.log_viewer.verticalScrollBar().setValue(
            self.log_viewer.verticalScrollBar().maximum()
        )

    def init_ui(self):
        self.setWindowTitle("Quick Git GUI")
        self.resize(750, 600)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # --- 1. Repo Info & Switcher Bar ---
        top_bar = QHBoxLayout()
        self.repo_label = QLabel(f"<b>Repo:</b> {self.repo_dir}")
        self.branch_label = QLabel("<b>Branch:</b> -")
        
        btn_open = QPushButton("Open Folder")
        btn_open.clicked.connect(self.choose_repo)
        
        top_bar.addWidget(self.repo_label)
        top_bar.addSpacing(15)
        top_bar.addWidget(self.branch_label)
        top_bar.addStretch()
        top_bar.addWidget(btn_open)
        main_layout.addLayout(top_bar)

        # --- 2. Action Toolbar ---
        action_bar = QHBoxLayout()
        
        btn_fetch = QPushButton("Fetch")
        btn_fetch.clicked.connect(lambda: [self.run_git(["fetch"]), self.refresh_status()])
        
        btn_pull = QPushButton("Pull")
        btn_pull.clicked.connect(lambda: [self.run_git(["pull"]), self.refresh_status()])
        
        btn_push = QPushButton("Push")
        btn_push.clicked.connect(lambda: [self.run_git(["push"]), self.refresh_status()])

        btn_stage_all = QPushButton("Stage All (git add .)")
        btn_stage_all.clicked.connect(self.stage_all)

        action_bar.addWidget(btn_fetch)
        action_bar.addWidget(btn_pull)
        action_bar.addWidget(btn_push)
        action_bar.addWidget(btn_stage_all)
        action_bar.addStretch()
        main_layout.addLayout(action_bar)

        # --- 3. Splitter: Changes List & Console Log ---
        splitter = QSplitter(Qt.Vertical)

        # File Changes Box
        changes_group = QGroupBox("Changed Files (git status)")
        changes_layout = QVBoxLayout(changes_group)
        self.file_list = QListWidget()
        changes_layout.addWidget(self.file_list)
        splitter.addWidget(changes_group)

        # Commit Message & Commit Action
        commit_group = QGroupBox("Commit")
        commit_layout = QHBoxLayout(commit_group)
        self.commit_input = QLineEdit()
        self.commit_input.setPlaceholderText("Enter commit message...")
        self.commit_input.returnPressed.connect(self.do_commit)
        
        btn_commit = QPushButton("Commit")
        btn_commit.clicked.connect(self.do_commit)
        
        commit_layout.addWidget(self.commit_input)
        commit_layout.addWidget(btn_commit)
        changes_layout.addWidget(commit_group)

        # Terminal / Log Box
        log_group = QGroupBox("Git Console Output")
        log_layout = QVBoxLayout(log_group)
        self.log_viewer = QTextEdit()
        self.log_viewer.setReadOnly(True)
        self.log_viewer.setFont(QFont("Courier New", 10))
        self.log_viewer.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4;")
        log_layout.addWidget(self.log_viewer)
        splitter.addWidget(log_group)

        main_layout.addWidget(splitter)

    # --- Git Logic Methods ---

    def choose_repo(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Git Repository")
        if folder:
            self.repo_dir = folder
            self.repo_label.setText(f"<b>Repo:</b> {self.repo_dir}")
            self.refresh_status()

    def refresh_status(self):
        """Updates the current branch and file status list."""
        self.file_list.clear()

        # Get Current Branch
        res_branch = subprocess.run(
            ["git", "branch", "--show-current"], 
            cwd=self.repo_dir, capture_output=True, text=True
        )
        branch_name = res_branch.stdout.strip() or "Detached / Not a Git repo"
        self.branch_label.setText(f"<b>Branch:</b> {branch_name}")

        # Get Status
        res_status = subprocess.run(
            ["git", "status", "--short"], 
            cwd=self.repo_dir, capture_output=True, text=True
        )
        if res_status.stdout:
            for line in res_status.stdout.splitlines():
                self.file_list.addItem(line)

    def stage_all(self):
        self.run_git(["add", "."])
        self.refresh_status()

    def do_commit(self):
        msg = self.commit_input.text().strip()
        if not msg:
            self.log("[Error]: Commit message cannot be empty!")
            return
        
        self.run_git(["commit", "-m", msg])
        self.commit_input.clear()
        self.refresh_status()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = GitGUI()
    window.show()
    sys.exit(app.exec())