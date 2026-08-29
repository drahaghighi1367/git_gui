# E:/git_gui/main.py
import sys
import os
import subprocess
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QPushButton, QTextEdit, QLineEdit, 
    QLabel, QFileDialog, QListWidget, QSplitter, QGroupBox,
    QComboBox, QMessageBox, QDialog, QFormLayout, QDialogButtonBox,
    QCheckBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class UserConfigDialog(QDialog):
    """Dialog to view and update git user name and email."""
    def __init__(self, current_name="", current_email="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configure Git User")
        self.resize(360, 160)

        layout = QFormLayout(self)

        self.name_input = QLineEdit(current_name)
        self.email_input = QLineEdit(current_email)
        self.is_global = QCheckBox("Apply globally (--global)")

        layout.addRow("User Name:", self.name_input)
        layout.addRow("User Email:", self.email_input)
        layout.addRow(self.is_global)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        return (
            self.name_input.text().strip(),
            self.email_input.text().strip(),
            self.is_global.isChecked()
        )


class AddRemoteDialog(QDialog):
    """Dialog to add a new git remote repository."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Remote Repository")
        self.resize(400, 140)

        layout = QFormLayout(self)

        self.name_input = QLineEdit("origin")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://github.com/user/repo.git or git@...")

        layout.addRow("Remote Name:", self.name_input)
        layout.addRow("Remote URL:", self.url_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        return self.name_input.text().strip(), self.url_input.text().strip()


class SimpleInputDialog(QDialog):
    """Generic single-input text prompt."""
    def __init__(self, title, label_text, placeholder="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(360, 100)

        layout = QFormLayout(self)
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText(placeholder)
        layout.addRow(label_text, self.input_field)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_text(self):
        return self.input_field.text().strip()


class SparseCheckoutDialog(QDialog):
    """Dialog to manage git sparse-checkout (remote-only / selective folder downloads)."""
    def __init__(self, repo_dir, run_git_fn, parent=None):
        super().__init__(parent)
        self.repo_dir = repo_dir
        self.run_git_fn = run_git_fn
        self.setWindowTitle("Sparse Checkout (Remote Only Folders)")
        self.resize(460, 340)
        self.init_ui()
        self.load_status()

    def init_ui(self):
        layout = QVBoxLayout(self)

        info_label = QLabel(
            "<b>Sparse Checkout</b> keeps all files safely on remote (GitHub),\n"
            "but only downloads the specific folders you specify below onto your local disk."
        )
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        self.status_label = QLabel("<b>Status:</b> Checking...")
        layout.addWidget(self.status_label)

        layout.addWidget(QLabel("<b>Included Folders (one folder name per line):</b>"))
        self.folders_input = QTextEdit()
        self.folders_input.setPlaceholderText("src\nfrontend\nassets")
        layout.addWidget(self.folders_input)

        btn_layout = QHBoxLayout()
        btn_apply = QPushButton("Apply Sparse Folders")
        btn_apply.clicked.connect(self.apply_sparse)

        btn_disable = QPushButton("Disable & Restore All Folders")
        btn_disable.clicked.connect(self.disable_sparse)

        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_disable)
        layout.addLayout(btn_layout)

        close_box = QDialogButtonBox(QDialogButtonBox.Close)
        close_box.rejected.connect(self.accept)
        layout.addWidget(close_box)

    def load_status(self):
        res = subprocess.run(
            ["git", "sparse-checkout", "list"],
            cwd=self.repo_dir, capture_output=True, text=True
        )
        if res.returncode == 0 and res.stdout.strip():
            self.status_label.setText("<b>Status:</b> <span style='color: #4CAF50;'>Active</span>")
            self.folders_input.setPlainText(res.stdout.strip())
        else:
            self.status_label.setText("<b>Status:</b> <span style='color: #888;'>Disabled (All files present on disk)</span>")
            self.folders_input.clear()

    def apply_sparse(self):
        raw_text = self.folders_input.toPlainText().strip()
        folders = [f.strip() for f in raw_text.splitlines() if f.strip()]
        if not folders:
            QMessageBox.warning(self, "No Folders", "Please enter at least one folder name to keep on disk.")
            return

        self.run_git_fn(["sparse-checkout", "init", "--cone"])
        self.run_git_fn(["sparse-checkout", "set"] + folders)
        self.load_status()
        QMessageBox.information(self, "Sparse Checkout", "Sparse checkout configured! Unselected folders removed from disk.")

    def disable_sparse(self):
        confirm = QMessageBox.question(
            self,
            "Restore All Folders",
            "This will download/materialize ALL remote repository files and folders back onto your disk. Continue?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        if confirm == QMessageBox.Yes:
            self.run_git_fn(["sparse-checkout", "disable"])
            self.load_status()
            QMessageBox.information(self, "Sparse Checkout", "Sparse checkout disabled. All files restored on disk.")


class GitGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.repo_dir = os.getcwd()  # Default to current directory
        self._updating_branches = False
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
        self.resize(860, 680)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # --- 1. Repo Info & Switcher Bar ---
        top_bar = QHBoxLayout()
        self.repo_label = QLabel(f"<b>Repo:</b> {self.repo_dir}")
        
        btn_open = QPushButton("Open Folder")
        btn_open.clicked.connect(self.choose_repo)
        
        btn_config = QPushButton("User Config")
        btn_config.clicked.connect(self.open_user_config)

        btn_remote = QPushButton("Add Remote")
        btn_remote.clicked.connect(self.open_add_remote)

        btn_sparse = QPushButton("Sparse Checkout (Remote Only)")
        btn_sparse.clicked.connect(self.open_sparse_checkout)

        top_bar.addWidget(self.repo_label)
        top_bar.addStretch()
        top_bar.addWidget(btn_sparse)
        top_bar.addWidget(btn_config)
        top_bar.addWidget(btn_remote)
        top_bar.addWidget(btn_open)
        main_layout.addLayout(top_bar)

        # --- 2. Branch Navigation & Management Bar ---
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
        btn_delete_branch.clicked.connect(self.delete_branch_dialog)
        branch_bar.addWidget(btn_delete_branch)

        btn_checkout_commit = QPushButton("Checkout Commit")
        btn_checkout_commit.clicked.connect(self.checkout_commit)
        branch_bar.addWidget(btn_checkout_commit)

        branch_bar.addStretch()
        main_layout.addLayout(branch_bar)

        # --- 3. Sync & Stage Toolbar ---
        action_bar = QHBoxLayout()
        
        btn_fetch = QPushButton("Fetch")
        btn_fetch.clicked.connect(lambda: [self.run_git(["fetch"]), self.refresh_status()])
        
        btn_pull = QPushButton("Pull")
        btn_pull.clicked.connect(lambda: [self.run_git(["pull"]), self.refresh_status()])
        
        btn_push = QPushButton("Push")
        btn_push.clicked.connect(self.do_push)

        btn_stage_all = QPushButton("Stage All")
        btn_stage_all.clicked.connect(self.stage_all)

        btn_unstage_all = QPushButton("Unstage All")
        btn_unstage_all.clicked.connect(self.unstage_all)

        action_bar.addWidget(btn_fetch)
        action_bar.addWidget(btn_pull)
        action_bar.addWidget(btn_push)
        action_bar.addSpacing(10)
        action_bar.addWidget(btn_stage_all)
        action_bar.addWidget(btn_unstage_all)
        action_bar.addStretch()
        main_layout.addLayout(action_bar)

        # --- 4. Stash & History Helpers Bar ---
        history_bar = QHBoxLayout()

        btn_stash = QPushButton("Stash Changes")
        btn_stash.clicked.connect(self.stash_save)
        
        btn_pop = QPushButton("Pop Stash")
        btn_pop.clicked.connect(self.stash_pop)

        btn_amend = QPushButton("Amend Last Commit")
        btn_amend.clicked.connect(self.amend_last_commit)

        btn_reset_soft = QPushButton("Soft Reset (HEAD~1)")
        btn_reset_soft.clicked.connect(self.reset_soft_prev_commit)

        btn_reset_hard = QPushButton("Hard Reset (HEAD~1)")
        btn_reset_hard.setStyleSheet("color: #ff5555;")
        btn_reset_hard.clicked.connect(self.reset_hard_prev_commit)

        history_bar.addWidget(btn_stash)
        history_bar.addWidget(btn_pop)
        history_bar.addSpacing(10)
        history_bar.addWidget(btn_amend)
        history_bar.addWidget(btn_reset_soft)
        history_bar.addWidget(btn_reset_hard)
        history_bar.addStretch()
        main_layout.addLayout(history_bar)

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
        """Updates branch list, active branch, and changed files."""
        self.file_list.clear()
        self.populate_branches()

        # Get Status
        res_status = subprocess.run(
            ["git", "status", "--short"], 
            cwd=self.repo_dir, capture_output=True, text=True
        )
        if res_status.stdout:
            for line in res_status.stdout.splitlines():
                self.file_list.addItem(line)

    def populate_branches(self):
        """Fetches local branches and updates the combo box."""
        self._updating_branches = True
        self.branch_combo.clear()

        # List local branches
        res = subprocess.run(
            ["git", "branch", "--list"],
            cwd=self.repo_dir, capture_output=True, text=True
        )

        current_index = 0
        if res.returncode == 0 and res.stdout:
            lines = res.stdout.splitlines()
            for idx, line in enumerate(lines):
                cleaned = line.strip()
                if cleaned.startswith("*"):
                    branch_name = cleaned.lstrip("* ").strip()
                    current_index = idx
                else:
                    branch_name = cleaned
                self.branch_combo.addItem(branch_name)

            self.branch_combo.setCurrentIndex(current_index)
        else:
            self.branch_combo.addItem("(No Git repo / Detached)")

        self._updating_branches = False

    def on_branch_selected(self, index):
        """Checkout when user selects a different branch in combo."""
        if self._updating_branches or index < 0:
            return
        
        target_branch = self.branch_combo.currentText()
        if target_branch and not target_branch.startswith("("):
            self.run_git(["checkout", target_branch])
            self.refresh_status()

    def create_new_branch(self):
        """Prompts for a new branch name and switches to it."""
        dialog = SimpleInputDialog("Create Branch", "New Branch Name:", "feature/my-feature", self)
        if dialog.exec():
            branch_name = dialog.get_text()
            if branch_name:
                self.run_git(["checkout", "-b", branch_name])
                self.refresh_status()

    def checkout_commit(self):
        """Prompts for a commit hash/ref and checks it out."""
        dialog = SimpleInputDialog("Checkout Commit", "Commit Hash / Tag:", "e.g. 7a1b3c4", self)
        if dialog.exec():
            ref = dialog.get_text()
            if ref:
                self.run_git(["checkout", ref])
                self.refresh_status()

    def reset_hard_prev_commit(self):
        """Performs a hard reset to HEAD~1 with a confirmation warning."""
        confirm = QMessageBox.warning(
            self,
            "Confirm Hard Reset",
            "Are you sure you want to perform a HARD reset to HEAD~1?\n\n"
            "All uncommitted changes and the last commit will be permanently discarded!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            self.run_git(["reset", "--hard", "HEAD~1"])
            self.refresh_status()

    def open_user_config(self):
        """Opens user name/email configuration dialog."""
        # Read current local config (fallback to global)
        name_res = subprocess.run(
            ["git", "config", "user.name"], 
            cwd=self.repo_dir, capture_output=True, text=True
        )
        email_res = subprocess.run(
            ["git", "config", "user.email"], 
            cwd=self.repo_dir, capture_output=True, text=True
        )

        curr_name = name_res.stdout.strip() if name_res.returncode == 0 else ""
        curr_email = email_res.stdout.strip() if email_res.returncode == 0 else ""

        dialog = UserConfigDialog(curr_name, curr_email, self)
        if dialog.exec():
            name, email, is_global = dialog.get_values()
            scope = ["--global"] if is_global else []
            
            if name:
                self.run_git(["config"] + scope + ["user.name", name])
            if email:
                self.run_git(["config"] + scope + ["user.email", email])

    def open_add_remote(self):
        """Opens dialog to add a git remote."""
        dialog = AddRemoteDialog(self)
        if dialog.exec():
            name, url = dialog.get_values()
            if name and url:
                self.run_git(["remote", "add", name, url])

    def open_sparse_checkout(self):
        """Opens dialog to manage remote-only folders via sparse-checkout."""
        dialog = SparseCheckoutDialog(self.repo_dir, self.run_git, self)
        dialog.exec()
        self.refresh_status()

    def do_push(self):
        """Attempts normal push; if no upstream branch is set, offers to set it automatically."""
        res = self.run_git(["push"])
        
        # Check if push failed due to missing upstream tracking branch
        if res and res.returncode != 0 and ("has no upstream branch" in (res.stderr or "") or "set-upstream" in (res.stderr or "")):
            curr_branch = self.branch_combo.currentText().strip()
            if curr_branch and not curr_branch.startswith("("):
                confirm = QMessageBox.question(
                    self,
                    "Set Upstream Branch?",
                    f"The branch '{curr_branch}' has no upstream set on remote.\n\n"
                    f"Do you want to run:\ngit push --set-upstream origin {curr_branch}?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes
                )
                if confirm == QMessageBox.Yes:
                    self.run_git(["push", "--set-upstream", "origin", curr_branch])
        
        self.refresh_status()

    def stage_all(self):
        self.run_git(["add", "."])
        self.refresh_status()

    def unstage_all(self):
        self.run_git(["restore", "--staged", "."])
        self.refresh_status()

    def stash_save(self):
        """Shelves uncommitted changes."""
        dialog = SimpleInputDialog("Stash Changes", "Stash message (optional):", "WIP on current feature", self)
        if dialog.exec():
            msg = dialog.get_text()
            if msg:
                self.run_git(["stash", "push", "-m", msg])
            else:
                self.run_git(["stash"])
            self.refresh_status()

    def stash_pop(self):
        """Applies and removes the most recent stash."""
        self.run_git(["stash", "pop"])
        self.refresh_status()

    def amend_last_commit(self):
        """Amends staged changes to the last commit."""
        msg = self.commit_input.text().strip()
        if msg:
            self.run_git(["commit", "--amend", "-m", msg])
            self.commit_input.clear()
        else:
            self.run_git(["commit", "--amend", "--no-edit"])
        self.refresh_status()

    def reset_soft_prev_commit(self):
        """Undoes the last commit but keeps all modified files staged."""
        confirm = QMessageBox.question(
            self,
            "Confirm Soft Reset",
            "Undo the last commit and keep all changed files staged (git reset --soft HEAD~1)?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        if confirm == QMessageBox.Yes:
            self.run_git(["reset", "--soft", "HEAD~1"])
            self.refresh_status()

    def delete_branch_dialog(self):
        """Prompts user to select a branch to delete."""
        current_branch = self.branch_combo.currentText().strip()
        branches = [
            self.branch_combo.itemText(i) 
            for i in range(self.branch_combo.count()) 
            if self.branch_combo.itemText(i) != current_branch and not self.branch_combo.itemText(i).startswith("(")
        ]

        if not branches:
            QMessageBox.information(self, "Delete Branch", "No other branches available to delete.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Delete Branch")
        dialog.resize(320, 130)

        layout = QFormLayout(dialog)
        combo = QComboBox()
        combo.addItems(branches)
        force_chk = QCheckBox("Force delete (-D)")
        
        layout.addRow("Select Branch:", combo)
        layout.addRow(force_chk)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec():
            target = combo.currentText()
            flag = "-D" if force_chk.isChecked() else "-d"
            self.run_git(["branch", flag, target])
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