# E:/git_gui/src/main_window.py
import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QTextEdit, QLineEdit, QLabel, 
    QFileDialog, QListWidget, QSplitter, QGroupBox,
    QComboBox, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from src.git_service import GitService
from src.dialogs import (
    UserConfigDialog, AddRemoteDialog, SimpleInputDialog, 
    DeleteBranchDialog, GitLFSDialog, SparseCheckoutDialog
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.git = GitService(os.getcwd(), self.log)
        self._updating_branches = False
        self.init_ui()
        self.refresh_status()

    def log(self, html_or_text: str):
        """Appends formatted messages to the console log pane."""
        self.log_viewer.append(html_or_text)
        self.log_viewer.verticalScrollBar().setValue(
            self.log_viewer.verticalScrollBar().maximum()
        )

    def init_ui(self):
        self.setWindowTitle("Git GUI Studio")
        self.resize(920, 720)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # --- Top Header: Repo & Quick Tools ---
        top_header = QHBoxLayout()
        self.repo_label = QLabel(f"<span style='color: #64748b;'>Repository:</span> <b>{self.git.repo_dir}</b>")
        
        btn_open = QPushButton("Open Repo")
        btn_open.clicked.connect(self.choose_repo)
        
        btn_config = QPushButton("User Config")
        btn_config.clicked.connect(self.open_user_config)

        btn_remote = QPushButton("Add Remote")
        btn_remote.clicked.connect(self.open_add_remote)

        btn_sparse = QPushButton("Sparse Checkout")
        btn_sparse.clicked.connect(self.open_sparse_checkout)

        btn_lfs = QPushButton("Git LFS")
        btn_lfs.clicked.connect(self.open_lfs_manager)

        top_header.addWidget(self.repo_label)
        top_header.addStretch()
        top_header.addWidget(btn_sparse)
        top_header.addWidget(btn_lfs)
        top_header.addWidget(btn_config)
        top_header.addWidget(btn_remote)
        top_header.addWidget(btn_open)
        main_layout.addLayout(top_header)

        # --- Branch Bar ---
        branch_bar = QHBoxLayout()
        branch_bar.addWidget(QLabel("<b>Branch:</b>"))

        self.branch_combo = QComboBox()
        self.branch_combo.setMinimumWidth(180)
        self.branch_combo.currentIndexChanged.connect(self.on_branch_selected)
        branch_bar.addWidget(self.branch_combo)

        btn_new_branch = QPushButton("+ New Branch")
        btn_new_branch.clicked.connect(self.create_new_branch)
        branch_bar.addWidget(btn_new_branch)

        btn_delete_branch = QPushButton("Delete Branch")
        btn_delete_branch.clicked.connect(self.delete_branch)
        branch_bar.addWidget(btn_delete_branch)

        btn_checkout_commit = QPushButton("Checkout Commit")
        btn_checkout_commit.clicked.connect(self.checkout_commit)
        branch_bar.addWidget(btn_checkout_commit)

        branch_bar.addStretch()
        main_layout.addLayout(branch_bar)

        # --- Action & Sync Toolbar ---
        action_bar = QHBoxLayout()
        
        btn_fetch = QPushButton("Fetch")
        btn_fetch.clicked.connect(lambda: [self.git.run(["fetch"]), self.refresh_status()])

        btn_pull = QPushButton("Pull")
        btn_pull.clicked.connect(lambda: [self.git.run(["pull"]), self.refresh_status()])

        btn_push = QPushButton("Push")
        btn_push.setObjectName("primaryBtn")
        btn_push.clicked.connect(self.do_push)

        btn_stage_all = QPushButton("Stage All")
        btn_stage_all.clicked.connect(self.stage_all)

        btn_unstage_all = QPushButton("Unstage All")
        btn_unstage_all.clicked.connect(self.unstage_all)

        btn_stash = QPushButton("Stash")
        btn_stash.clicked.connect(self.stash_save)

        btn_pop = QPushButton("Pop Stash")
        btn_pop.clicked.connect(self.stash_pop)

        btn_amend = QPushButton("Amend Last")
        btn_amend.clicked.connect(self.amend_last_commit)

        btn_soft_reset = QPushButton("Soft Reset (HEAD~1)")
        btn_soft_reset.clicked.connect(self.reset_soft)

        btn_hard_reset = QPushButton("Hard Reset (HEAD~1)")
        btn_hard_reset.setObjectName("dangerBtn")
        btn_hard_reset.clicked.connect(self.reset_hard)

        action_bar.addWidget(btn_fetch)
        action_bar.addWidget(btn_pull)
        action_bar.addWidget(btn_push)
        action_bar.addSpacing(6)
        action_bar.addWidget(btn_stage_all)
        action_bar.addWidget(btn_unstage_all)
        action_bar.addSpacing(6)
        action_bar.addWidget(btn_stash)
        action_bar.addWidget(btn_pop)
        action_bar.addWidget(btn_amend)
        action_bar.addWidget(btn_soft_reset)
        action_bar.addWidget(btn_hard_reset)
        action_bar.addStretch()
        main_layout.addLayout(action_bar)

        # --- Splitter: Changes List & Git Console Output ---
        splitter = QSplitter(Qt.Vertical)

        # Changes Pane
        changes_group = QGroupBox("Changed Files (Working Directory)")
        changes_layout = QVBoxLayout(changes_group)
        self.file_list = QListWidget()
        changes_layout.addWidget(self.file_list)

        # Commit Bar
        commit_layout = QHBoxLayout()
        self.commit_input = QLineEdit()
        self.commit_input.setPlaceholderText("Write a commit message... (Press Enter or click Commit)")
        self.commit_input.returnPressed.connect(self.do_commit)
        
        btn_commit = QPushButton("Commit")
        btn_commit.setObjectName("primaryBtn")
        btn_commit.clicked.connect(self.do_commit)
        
        commit_layout.addWidget(self.commit_input)
        commit_layout.addWidget(btn_commit)
        changes_layout.addLayout(commit_layout)
        splitter.addWidget(changes_group)

        # Console Output Pane
        console_group = QGroupBox("Git Console Output")
        console_layout = QVBoxLayout(console_group)
        self.log_viewer = QTextEdit()
        self.log_viewer.setReadOnly(True)
        self.log_viewer.setFont(QFont("Consolas", 10))
        self.log_viewer.setStyleSheet("background-color: #020617; border: 1px solid #1e293b; color: #38bdf8;")
        console_layout.addWidget(self.log_viewer)
        splitter.addWidget(console_group)

        splitter.setSizes([340, 240])
        main_layout.addWidget(splitter)

    # --- Actions and Event Handlers ---

    def choose_repo(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Git Repository")
        if folder:
            self.git.set_repo_dir(folder)
            self.repo_label.setText(f"<span style='color: #64748b;'>Repository:</span> <b>{folder}</b>")
            self.refresh_status()

    def refresh_status(self):
        self.populate_branches()
        self.file_list.clear()
        
        changed_files = self.git.get_status_short()
        for f in changed_files:
            self.file_list.addItem(f)

    def populate_branches(self):
        self._updating_branches = True
        self.branch_combo.clear()
        
        branches = self.git.get_branches()
        curr_branch = self.git.get_current_branch()

        if branches:
            for b in branches:
                self.branch_combo.addItem(b)
            index = self.branch_combo.findText(curr_branch)
            if index >= 0:
                self.branch_combo.setCurrentIndex(index)
        else:
            self.branch_combo.addItem(curr_branch)

        self._updating_branches = False

    def on_branch_selected(self, index: int):
        if self._updating_branches or index < 0:
            return
        branch_name = self.branch_combo.currentText()
        if branch_name and not branch_name.startswith("("):
            self.git.run(["checkout", branch_name])
            self.refresh_status()

    def create_new_branch(self):
        dialog = SimpleInputDialog("Create Branch", "New Branch Name:", "feature/my-feature", self)
        if dialog.exec():
            name = dialog.get_text()
            if name:
                self.git.run(["checkout", "-b", name])
                self.refresh_status()

    def delete_branch(self):
        current_branch = self.git.get_current_branch()
        branches = [b for b in self.git.get_branches() if b != current_branch]
        if not branches:
            QMessageBox.information(self, "Delete Branch", "No other branches to delete.")
            return

        dialog = DeleteBranchDialog(branches, self)
        if dialog.exec():
            branch_to_delete, force = dialog.get_values()
            flag = "-D" if force else "-d"
            self.git.run(["branch", flag, branch_to_delete])
            self.refresh_status()

    def checkout_commit(self):
        dialog = SimpleInputDialog("Checkout Commit", "Commit Hash / Tag:", "e.g. 7a1b3c4", self)
        if dialog.exec():
            ref = dialog.get_text()
            if ref:
                self.git.run(["checkout", ref])
                self.refresh_status()

    def do_push(self):
        res = self.git.run(["push"])
        if res and res.returncode != 0 and ("has no upstream branch" in (res.stderr or "") or "set-upstream" in (res.stderr or "")):
            curr_branch = self.git.get_current_branch()
            confirm = QMessageBox.question(
                self,
                "Set Upstream Branch?",
                f"The branch '{curr_branch}' has no upstream set on remote.\n\n"
                f"Run: git push --set-upstream origin {curr_branch}?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            if confirm == QMessageBox.Yes:
                self.git.run(["push", "--set-upstream", "origin", curr_branch])
        self.refresh_status()

    def do_commit(self):
        msg = self.commit_input.text().strip()
        if not msg:
            self.log("<span style='color: #f87171;'>[Error]: Commit message cannot be empty!</span>")
            return
        self.git.run(["commit", "-m", msg])
        self.commit_input.clear()
        self.refresh_status()

    def stage_all(self):
        self.git.run(["add", "."])
        self.refresh_status()

    def unstage_all(self):
        self.git.run(["restore", "--staged", "."])
        self.refresh_status()

    def stash_save(self):
        dialog = SimpleInputDialog("Stash Changes", "Message (optional):", "WIP", self)
        if dialog.exec():
            msg = dialog.get_text()
            cmd = ["stash", "push", "-m", msg] if msg else ["stash"]
            self.git.run(cmd)
            self.refresh_status()

    def stash_pop(self):
        self.git.run(["stash", "pop"])
        self.refresh_status()

    def amend_last_commit(self):
        msg = self.commit_input.text().strip()
        cmd = ["commit", "--amend", "-m", msg] if msg else ["commit", "--amend", "--no-edit"]
        self.git.run(cmd)
        if msg:
            self.commit_input.clear()
        self.refresh_status()

    def reset_soft(self):
        confirm = QMessageBox.question(
            self,
            "Confirm Soft Reset",
            "Undo the last commit and keep all changed files staged (git reset --soft HEAD~1)?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        if confirm == QMessageBox.Yes:
            self.git.run(["reset", "--soft", "HEAD~1"])
            self.refresh_status()

    def reset_hard(self):
        confirm = QMessageBox.warning(
            self,
            "Confirm Hard Reset",
            "Are you sure you want to perform a HARD reset to HEAD~1?\n\n"
            "All uncommitted changes and the last commit will be permanently discarded!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            self.git.run(["reset", "--hard", "HEAD~1"])
            self.refresh_status()

    def open_user_config(self):
        name, email = self.git.get_user_config()
        dialog = UserConfigDialog(name, email, self)
        if dialog.exec():
            new_name, new_email, is_global = dialog.get_values()
            scope = ["--global"] if is_global else []
            if new_name:
                self.git.run(["config"] + scope + ["user.name", new_name])
            if new_email:
                self.git.run(["config"] + scope + ["user.email", new_email])

    def open_add_remote(self):
        dialog = AddRemoteDialog(self)
        if dialog.exec():
            name, url = dialog.get_values()
            if name and url:
                self.git.run(["remote", "add", name, url])

    def open_sparse_checkout(self):
        dialog = SparseCheckoutDialog(self.git, self)
        dialog.exec()
        self.refresh_status()

    def open_lfs_manager(self):
        dialog = GitLFSDialog(self.git, self)
        dialog.exec()
        self.refresh_status()