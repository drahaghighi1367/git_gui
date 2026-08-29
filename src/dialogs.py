# E:/git_gui/src/dialogs.py
import subprocess
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QCheckBox, 
    QDialogButtonBox, QVBoxLayout, QLabel, QTextEdit, 
    QHBoxLayout, QPushButton, QMessageBox, QListWidget,
    QGroupBox, QRadioButton, QComboBox
)


class UserConfigDialog(QDialog):
    def __init__(self, current_name="", current_email="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Git User Configuration")
        self.resize(380, 160)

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
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Git Remote")
        self.resize(420, 140)

        layout = QFormLayout(self)
        self.name_input = QLineEdit("origin")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://github.com/user/repo.git")

        layout.addRow("Remote Name:", self.name_input)
        layout.addRow("Remote URL:", self.url_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        return self.name_input.text().strip(), self.url_input.text().strip()


class SimpleInputDialog(QDialog):
    def __init__(self, title: str, label_text: str, placeholder: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(380, 120)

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


class DeleteBranchDialog(QDialog):
    def __init__(self, branches: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Delete Branch")
        self.resize(340, 140)

        layout = QFormLayout(self)
        self.combo = QComboBox()
        self.combo.addItems(branches)
        self.force_chk = QCheckBox("Force delete (-D)")

        layout.addRow("Select Branch:", self.combo)
        layout.addRow(self.force_chk)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        return self.combo.currentText(), self.force_chk.isChecked()


class GitLFSDialog(QDialog):
    def __init__(self, git_service, parent=None):
        super().__init__(parent)
        self.git = git_service
        self.setWindowTitle("Git LFS (Large File Storage)")
        self.resize(520, 440)
        self.init_ui()
        self.load_lfs_info()

    def init_ui(self):
        layout = QVBoxLayout(self)

        info_label = QLabel(
            "<b>Git LFS</b> uploads large files directly to GitHub/Remote and keeps only "
            "tiny 130-byte pointer files in your local <code>.git</code> repository."
        )
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        track_group = QGroupBox("Track File Pattern")
        track_layout = QHBoxLayout(track_group)
        self.track_input = QLineEdit()
        self.track_input.setPlaceholderText("e.g. *.pdf, *.zip, data/*")
        btn_track = QPushButton("Track with LFS")
        btn_track.clicked.connect(self.do_track)
        track_layout.addWidget(self.track_input)
        track_layout.addWidget(btn_track)
        layout.addWidget(track_group)

        layout.addWidget(QLabel("<b>Files Currently Tracked by LFS:</b>"))
        self.lfs_list = QListWidget()
        layout.addWidget(self.lfs_list)

        actions_layout = QHBoxLayout()
        btn_prune = QPushButton("Prune Local Cache (Free .git Space)")
        btn_prune.setObjectName("warningBtn")
        btn_prune.clicked.connect(self.do_prune)

        btn_pull_lfs = QPushButton("Download LFS Files (git lfs pull)")
        btn_pull_lfs.clicked.connect(self.do_pull_lfs)

        actions_layout.addWidget(btn_prune)
        actions_layout.addWidget(btn_pull_lfs)
        layout.addLayout(actions_layout)

        close_box = QDialogButtonBox(QDialogButtonBox.Close)
        close_box.rejected.connect(self.accept)
        layout.addWidget(close_box)

    def load_lfs_info(self):
        self.lfs_list.clear()
        res = subprocess.run(
            ["git", "lfs", "ls-files"],
            cwd=self.git.repo_dir, capture_output=True, text=True
        )
        if res.returncode == 0 and res.stdout.strip():
            for line in res.stdout.splitlines():
                self.lfs_list.addItem(line)
        else:
            self.lfs_list.addItem("(No LFS-tracked files found)")

    def do_track(self):
        pattern = self.track_input.text().strip()
        if not pattern:
            QMessageBox.warning(self, "Warning", "Please enter a pattern (e.g. *.pdf)")
            return

        self.git.run(["lfs", "install"])
        self.git.run(["lfs", "track", pattern])
        self.git.run(["add", ".gitattributes"])
        self.track_input.clear()
        self.load_lfs_info()
        QMessageBox.information(self, "LFS", f"Now tracking '{pattern}' with Git LFS!\n.gitattributes staged.")

    def do_prune(self):
        confirm = QMessageBox.question(
            self,
            "Prune Local LFS Cache",
            "This will delete downloaded LFS binary files from your local .git cache.\n"
            "Ensure you have pushed all commits to GitHub first!\n\nProceed?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        if confirm == QMessageBox.Yes:
            self.git.run(["lfs", "prune", "-f"])
            self.load_lfs_info()
            QMessageBox.information(self, "LFS Pruned", "Local LFS cache pruned! Space freed.")

    def do_pull_lfs(self):
        self.git.run(["lfs", "pull"])
        self.load_lfs_info()
        QMessageBox.information(self, "LFS Pull", "LFS files downloaded from remote.")


class SparseCheckoutDialog(QDialog):
    def __init__(self, git_service, parent=None):
        super().__init__(parent)
        self.git = git_service
        self.setWindowTitle("Sparse Checkout (Remote-Only Folders)")
        self.resize(500, 420)
        self.init_ui()
        self.load_status()

    def init_ui(self):
        layout = QVBoxLayout(self)

        info_label = QLabel(
            "<b>Sparse Checkout</b> keeps folders safely on remote (GitHub),\n"
            "while controlling which folders are downloaded to your disk."
        )
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        self.status_label = QLabel("<b>Status:</b> Checking...")
        layout.addWidget(self.status_label)

        mode_group = QGroupBox("Select Mode:")
        mode_layout = QVBoxLayout(mode_group)
        self.radio_exclude = QRadioButton("Exclude mode: HIDE these folders from local disk (Stay on GitHub)")
        self.radio_include = QRadioButton("Include mode: Keep ONLY these folders on local disk")
        self.radio_exclude.setChecked(True)
        mode_layout.addWidget(self.radio_exclude)
        mode_layout.addWidget(self.radio_include)
        layout.addWidget(mode_group)

        layout.addWidget(QLabel("<b>Folder Names (one per line):</b>"))
        self.folders_input = QTextEdit()
        self.folders_input.setPlaceholderText("remote_only\nheavy_datasets")
        layout.addWidget(self.folders_input)

        btn_layout = QHBoxLayout()
        btn_apply = QPushButton("Apply Sparse Setting")
        btn_apply.setObjectName("primaryBtn")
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
            cwd=self.git.repo_dir, capture_output=True, text=True
        )
        if res.returncode == 0 and res.stdout.strip():
            self.status_label.setText("<b>Status:</b> <span style='color: #10b981;'>Active</span>")
            lines = res.stdout.strip().splitlines()
            neg_patterns = [line.lstrip("!/").strip() for line in lines if line.startswith("!")]
            if neg_patterns:
                self.radio_exclude.setChecked(True)
                self.folders_input.setPlainText("\n".join(neg_patterns))
            else:
                self.radio_include.setChecked(True)
                cleaned = [line.strip() for line in lines if line.strip() and line.strip() != "/*"]
                self.folders_input.setPlainText("\n".join(cleaned))
        else:
            self.status_label.setText("<b>Status:</b> <span style='color: #94a3b8;'>Disabled (All folders on disk)</span>")
            self.folders_input.clear()

    def apply_sparse(self):
        raw_text = self.folders_input.toPlainText().strip()
        folders = [f.strip().strip("/") for f in raw_text.splitlines() if f.strip()]
        if not folders:
            QMessageBox.warning(self, "No Folders", "Please enter at least one folder name.")
            return

        if self.radio_exclude.isChecked():
            patterns = ["/*"] + [f"!/{f}" for f in folders]
            self.git.run(["sparse-checkout", "set", "--no-cone"] + patterns)
        else:
            self.git.run(["sparse-checkout", "set", "--cone"] + folders)

        self.load_status()
        QMessageBox.information(self, "Sparse Checkout", "Sparse checkout configured successfully.")

    def disable_sparse(self):
        confirm = QMessageBox.question(
            self,
            "Restore All Folders",
            "This will download/materialize ALL remote repository folders back onto your disk. Continue?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        if confirm == QMessageBox.Yes:
            self.git.run(["sparse-checkout", "disable"])
            self.load_status()
            QMessageBox.information(self, "Sparse Checkout", "Sparse checkout disabled. All files restored.")