import sys
import os
import re
import multiprocessing
import json
import shutil
import tempfile
import subprocess
import shlex
import platform
import hashlib
from datetime import datetime, timezone
import urllib.request
import urllib.parse
from urllib.error import HTTPError, URLError

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QCheckBox, QPlainTextEdit, QSplitter, QLabel,
    QTabWidget, QFileDialog, QComboBox, QLineEdit, QListWidget,
    QListWidgetItem, QToolBar, QTreeView, QMessageBox, QStackedWidget, QDialog, QFormLayout, QSpinBox, QDialogButtonBox, QInputDialog, QMenu, QScrollArea, QToolButton, QSplashScreen, QFontComboBox, QProgressDialog
)
from PyQt6.QtCore import Qt, QTimer, QProcess, QProcessEnvironment, QThread, pyqtSignal, QSettings, QSize, QEvent
from PyQt6.QtGui import QFont, QColor, QAction, QKeySequence, QFileSystemModel, QPixmap, QIcon, QDesktopServices, QTextCursor
from PyQt6.QtCore import QUrl
from PyQt6.Qsci import QsciScintilla, QsciLexerPython, QsciAPIs

try:
    import jedi
    HAS_JEDI = True
except ImportError:
    HAS_JEDI = False

# Jedi's helper process can relaunch the frozen application executable. Keep
# completion disabled in PyInstaller builds to avoid duplicate IDE windows.
if getattr(sys, "frozen", False):
    HAS_JEDI = False

APP_RESOURCE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))

NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
# Private Python and Git shipped beside the app (created by bundle.py).
RUNTIME_DIR = os.path.join(os.path.dirname(os.path.abspath(
    sys.executable if getattr(sys, "frozen", False) else __file__)), "runtime")
BUNDLED_PYTHON = os.path.join(RUNTIME_DIR, "python", "python.exe")
# Added to the end of PATH, so tools the user already installed still come first.
for _folder in (os.path.join(RUNTIME_DIR, "git", "cmd"), os.path.dirname(BUNDLED_PYTHON)):
    if os.path.isdir(_folder):
        os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + _folder

SUPABASE_URL = "https://enhuxivovlwwtwkfagdv.supabase.co"
SUPABASE_ANON_KEY = "sb_publishable_oJX-aN83dhKdMJT8-l0nEQ_M38ea9d2"
APP_VERSION = "1.3.0"
GITHUB_REPO = "pixel11542/PyForge"
GITHUB_RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

THEMES = {
    "GitHub Dark": {
        "ui_bg": "#0d1117",
        "panel_bg": "#161b22",
        "border": "#30363d",
        "btn_bg": "#21262d",
        "btn_hover": "#30363d",
        "fg": "#e6edf3",
        "caret": "#ffffff",
        "caret_line": "#1f242c",
        "margin_bg": "#0d1117",
        "margin_fg": "#8b949e",
        "tokens": {
            QsciLexerPython.Default: "#e6edf3",
            QsciLexerPython.Comment: "#8b949e",
            QsciLexerPython.Number: "#79c0ff",
            "string_group": "#a5d6ff",
            "fstring_group": "#a5d6ff",
            QsciLexerPython.ClassName: "#ffa657",
            QsciLexerPython.FunctionMethodName: "#d2a8ff",
            QsciLexerPython.Operator: "#ff7b72",
            QsciLexerPython.Identifier: "#e6edf3",
            QsciLexerPython.CommentBlock: "#8b949e",
            QsciLexerPython.UnclosedString: "#ffa198",
            QsciLexerPython.HighlightedIdentifier: "#79c0ff",
            QsciLexerPython.Decorator: "#ffa657",
            QsciLexerPython.Keyword: "#ff7b72",
        }
    },
    "IDLE Classic": {
        "ui_bg": "#f0f0f0",
        "panel_bg": "#ffffff",
        "border": "#cccccc",
        "btn_bg": "#e4e4e4",
        "btn_hover": "#d4d4d4",
        "fg": "#000000",
        "caret": "#000000",
        "caret_line": "#f3f6fa",
        "margin_bg": "#f0f0f0",
        "margin_fg": "#666666",
        "tokens": {
            QsciLexerPython.Default: "#000000",
            QsciLexerPython.Comment: "#dd0000",
            QsciLexerPython.Number: "#000000",
            "string_group": "#00aa00",
            "fstring_group": "#00aa00",
            QsciLexerPython.ClassName: "#0000ff",
            QsciLexerPython.FunctionMethodName: "#0000ff",
            QsciLexerPython.Operator: "#000000",
            QsciLexerPython.Identifier: "#000000",
            QsciLexerPython.CommentBlock: "#dd0000",
            QsciLexerPython.UnclosedString: "#dd0000",
            QsciLexerPython.HighlightedIdentifier: "#900090",
            QsciLexerPython.Decorator: "#900090",
            QsciLexerPython.Keyword: "#ff7700",
        }
    },
    "IDLE Dark": {
        "ui_bg": "#1e1e1e",
        "panel_bg": "#252526",
        "border": "#3c3c3c",
        "btn_bg": "#333333",
        "btn_hover": "#444444",
        "fg": "#ffffff",
        "caret": "#ffffff",
        "caret_line": "#2d2d30",
        "margin_bg": "#1e1e1e",
        "margin_fg": "#858585",
        "tokens": {
            QsciLexerPython.Default: "#ffffff",
            QsciLexerPython.Comment: "#dd0000",
            QsciLexerPython.Number: "#ffffff",
            "string_group": "#02d502",
            "fstring_group": "#02d502",
            QsciLexerPython.ClassName: "#5e9eff",
            QsciLexerPython.FunctionMethodName: "#5e9eff",
            QsciLexerPython.Operator: "#ffffff",
            QsciLexerPython.Identifier: "#ffffff",
            QsciLexerPython.CommentBlock: "#dd0000",
            QsciLexerPython.UnclosedString: "#ff5555",
            QsciLexerPython.HighlightedIdentifier: "#ef60ef",
            QsciLexerPython.Decorator: "#ef60ef",
            QsciLexerPython.Keyword: "#ff8000",
        }
    }
}


def discover_python_interpreters():
    """Find available Python interpreters on the system without flashing console windows."""
    interpreters = []
    seen = set()

    def add_interp(path_str):
        if not path_str:
            return
        p = os.path.abspath(path_str)
        if p in seen or not os.path.isfile(p):
            return
        try:
            res = subprocess.run(
                [p, "--version"],
                capture_output=True,
                text=True,
                timeout=2,
                creationflags=NO_WINDOW
            )
            ver = (res.stdout or res.stderr).strip()
            if res.returncode == 0 and ver.startswith("Python "):
                seen.add(p)
                interpreters.append((f"{ver} ({p})", p))
        except Exception:
            pass

    add_interp(BUNDLED_PYTHON)
    if not getattr(sys, "frozen", False):
        add_interp(sys.executable)

    if os.name == "nt":
        try:
            res = subprocess.run(
                ["py", "-0p"],
                capture_output=True,
                text=True,
                timeout=2,
                creationflags=NO_WINDOW
            )
            for line in res.stdout.splitlines():
                # Keep the whole path, including any spaces.
                found_path = re.search(r"[A-Za-z]:\\.*$", line.strip())
                if found_path:
                    candidate = found_path.group(0)
                    if os.path.isfile(candidate):
                        add_interp(candidate)
        except Exception:
            pass

    for name in ["python", "python3", "python3.15", "python3.14", "python3.13", "python3.12", "python3.11"]:
        found = shutil.which(name)
        if found:
            add_interp(found)

    for venv_dir in [".venv", "venv", "env"]:
        if os.name == "nt":
            add_interp(os.path.join(venv_dir, "Scripts", "python.exe"))
        else:
            add_interp(os.path.join(venv_dir, "bin", "python"))

    return interpreters


class PyPISearchWorker(QThread):
    """Background thread to search PyPI packages without freezing the UI."""
    results_ready = pyqtSignal(list)

    def __init__(self, query):
        super().__init__()
        self.query = query.strip()

    def run(self):
        if not self.query:
            self.results_ready.emit([])
            return
        # This PyPI endpoint looks up one project by name; it is not a free-text
        # search endpoint. Escape the whole path component so reserved characters
        # cannot change the URL path.
        pkg_name = urllib.parse.quote(self.query, safe="")
        url = f"https://pypi.org/pypi/{pkg_name}/json"
        req = urllib.request.Request(url, headers={"User-Agent": "PythonIDE/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            info = data.get("info", {})
            self.results_ready.emit([{
                "name": info.get("name", self.query),
                "version": info.get("version", ""),
                "summary": info.get("summary") or "No description available."
            }])
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                message = "No exact PyPI project match. Enter a package name and try Install to check via pip."
            else:
                message = f"PyPI returned HTTP {exc.code}; try again later."
            self.results_ready.emit([{"name": self.query, "version": "", "summary": message}])
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            self.results_ready.emit([{"name": self.query, "version": "", "summary": f"Could not reach PyPI: {exc}"}])



class SubprocessWorker(QThread):
    """Run a short subprocess without blocking the GUI thread."""
    completed = pyqtSignal(object)

    def __init__(self, command, cwd=None, parent=None):
        super().__init__(parent)
        self.command = command
        self.cwd = cwd

    def run(self):
        try:
            result = subprocess.run(
                self.command, cwd=self.cwd, capture_output=True, text=True,
                timeout=10, creationflags=NO_WINDOW
            )
            self.completed.emit((result.stdout, result.stderr, result.returncode, None))
        except Exception as exc:
            self.completed.emit(("", "", -1, str(exc)))

class GitStatusWorker(QThread):
    completed = pyqtSignal(object)

    def __init__(self, repo_dir, parent=None):
        super().__init__(parent)
        self.repo_dir = repo_dir

    def run(self):
        try:
            status = subprocess.run(["git", "status", "--short", "--branch"], cwd=self.repo_dir, capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW)
            remote = subprocess.run(["git", "remote", "get-url", "origin"], cwd=self.repo_dir, capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW)
            self.completed.emit((status.stdout, status.stderr, status.returncode, remote.stdout.strip() if remote.returncode == 0 else "", None))
        except Exception as exc:
            self.completed.emit(("", "", -1, "", str(exc)))


class FeedbackSubmitWorker(QThread):
    completed = pyqtSignal(bool, str, bool)

    def __init__(self, feedback_entry, offline_path, parent=None):
        super().__init__(parent)
        self.feedback_entry = feedback_entry
        self.offline_path = offline_path

    def run(self):
        body = json.dumps([self.feedback_entry], ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            f"{SUPABASE_URL.rstrip('/')}/rest/v1/feedback",
            data=body,
            headers={
                "apikey": SUPABASE_ANON_KEY,
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                if not 200 <= response.status < 300:
                    raise RuntimeError(f"Supabase returned HTTP {response.status}.")
            self.completed.emit(True, "Feedback sent. Thank you!", False)
            return
        except HTTPError as exc:
            try:
                response_body = exc.read().decode("utf-8", errors="replace").strip()
            except Exception:
                response_body = ""
            detail = response_body or str(exc.reason)
            error_text = f"HTTP Error {exc.code}: {detail}"
        except Exception as exc:
            error_text = str(exc)

        try:
            os.makedirs(os.path.dirname(self.offline_path), exist_ok=True)
            with open(self.offline_path, "a", encoding="utf-8", newline="\n") as feedback_file:
                feedback_file.write(json.dumps(self.feedback_entry, ensure_ascii=False) + "\n")
            self.completed.emit(
                False,
                f"Could not send feedback right now ({error_text}). It was saved locally to:\n{self.offline_path}",
                True,
            )
        except OSError as exc:
            self.completed.emit(
                False,
                f"Could not send feedback ({error_text}) or save it locally ({exc}). Please copy your message before closing.",
                False,
            )


class UpdateCheckWorker(QThread):
    completed = pyqtSignal(object, str)

    def run(self):
        try:
            request = urllib.request.Request(
                GITHUB_RELEASES_API_URL,
                headers={"Accept": "application/vnd.github+json", "User-Agent": "PyForge-Updater"},
            )
            with urllib.request.urlopen(request, timeout=15) as response:
                release = json.loads(response.read().decode("utf-8"))
            if not isinstance(release, dict) or not release.get("html_url"):
                raise ValueError("GitHub did not return a valid latest release.")
            self.completed.emit(release, "")
        except Exception as exc:
            self.completed.emit({}, str(exc))


class UpdateDownloadWorker(QThread):
    progress = pyqtSignal(int)
    completed = pyqtSignal(bool, str, str)

    def __init__(self, download_url, parent=None):
        super().__init__(parent)
        self.download_url = download_url
        self.destination = os.path.join(tempfile.gettempdir(), "PyForge_update.exe")

    def run(self):
        try:
            if os.path.exists(self.destination):
                os.remove(self.destination)
            request = urllib.request.Request(
                self.download_url,
                headers={"User-Agent": "PyForge-Updater", "Accept": "application/octet-stream"},
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                total = int(response.headers.get("Content-Length", "0") or 0)
                received = 0
                with open(self.destination, "wb") as update_file:
                    while True:
                        if self.isInterruptionRequested():
                            raise InterruptedError("Download canceled.")
                        chunk = response.read(1024 * 256)
                        if not chunk:
                            break
                        update_file.write(chunk)
                        received += len(chunk)
                        self.progress.emit(int(received * 100 / total) if total > 0 else -1)
            if not os.path.isfile(self.destination) or os.path.getsize(self.destination) <= 1_000_000:
                raise ValueError("The downloaded PyForge.exe is missing or smaller than 1 MB.")
            self.completed.emit(True, self.destination, "Update downloaded successfully.")
        except Exception as exc:
            try:
                if os.path.exists(self.destination):
                    os.remove(self.destination)
            except OSError:
                pass
            self.completed.emit(False, self.destination, str(exc))


class FeedbackDialog(QDialog):
    def __init__(self, ide, parent=None):
        super().__init__(parent or ide)
        self.ide = ide
        self.worker = None
        self.setWindowTitle("Send Feedback to PyForge")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.category_box = QComboBox()
        self.category_box.addItems(["Bug Report", "Feature Request", "UI / UX Feedback", "General"])
        form.addRow("Category", self.category_box)

        self.message_edit = QPlainTextEdit()
        self.message_edit.setPlaceholderText("Describe the bug, idea, or feedback...")
        self.message_edit.setMinimumHeight(150)
        self.message_edit.textChanged.connect(self.limit_message_length)
        form.addRow("Message", self.message_edit)

        self.contact_edit = QLineEdit()
        self.contact_edit.setPlaceholderText("Email or Discord/GitHub username (optional)")
        form.addRow("Contact", self.contact_edit)

        self.include_system_info = QCheckBox("Include system info to help debug issues")
        self.include_system_info.setChecked(True)
        form.addRow("", self.include_system_info)
        layout.addLayout(form)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        button_row = QHBoxLayout()
        button_row.addStretch()
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        self.submit_button = QPushButton("Submit Feedback")
        self.submit_button.setDefault(True)
        self.submit_button.clicked.connect(self.submit_feedback)
        button_row.addWidget(self.cancel_button)
        button_row.addWidget(self.submit_button)
        layout.addLayout(button_row)

    def limit_message_length(self):
        text = self.message_edit.toPlainText()
        if len(text) > 4000:
            cursor = self.message_edit.textCursor()
            self.message_edit.blockSignals(True)
            self.message_edit.setPlainText(text[:4000])
            cursor.movePosition(cursor.MoveOperation.End)
            self.message_edit.setTextCursor(cursor)
            self.message_edit.blockSignals(False)
            self.status_label.setText("Message limit: 4,000 characters.")

    def submit_feedback(self):
        message = self.message_edit.toPlainText().strip()
        if not message:
            self.status_label.setText("Please enter a message before submitting.")
            self.message_edit.setFocus()
            return
        feedback_entry = {
            "category": self.category_box.currentText(),
            "message": message,
            "contact": self.contact_edit.text().strip() or None,
            "app_version": APP_VERSION,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if self.include_system_info.isChecked():
            feedback_entry.update({
                "os_info": platform.platform(),
                "python_version": sys.version.split()[0],
                "python_executable": self.ide.current_python(),
                "theme": self.ide.current_theme_name,
            })
        projects_dir = os.path.join(os.path.expanduser("~"), "Documents", "PyForge")
        offline_path = os.path.join(projects_dir, "unsent_feedback.jsonl")
        self.worker = FeedbackSubmitWorker(feedback_entry, offline_path, self)
        self.worker.completed.connect(self.on_submission_finished)
        self.submit_button.setEnabled(False)
        self.submit_button.setText("Sending...")
        self.cancel_button.setEnabled(False)
        self.status_label.setText("Sending feedback securely...")
        self.worker.start()

    def on_submission_finished(self, success, message, saved_offline):
        if self.worker and self.worker.isRunning():
            self.worker.wait()
        self.status_label.setText(message)
        if success:
            QMessageBox.information(self, "Feedback", message)
            self.accept()
        elif saved_offline:
            QMessageBox.information(self, "Feedback Saved", message)
            self.accept()
        else:
            QMessageBox.warning(self, "Feedback Not Sent", message)
            self.submit_button.setEnabled(True)
            self.submit_button.setText("Submit Feedback")
            self.cancel_button.setEnabled(True)

    def reject(self):
        if self.worker and self.worker.isRunning():
            return
        super().reject()


class ImagePreview(QWidget):
    def __init__(self, file_path, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.source_pixmap = QPixmap(file_path)
        self.image_label.setMinimumSize(1, 1)
        if self.source_pixmap.isNull():
            self.image_label.setText(f"Could not preview image:\n{file_path}")
        else:
            self.image_label.setToolTip(f"{self.source_pixmap.width()} x {self.source_pixmap.height()} pixels")
        self.scroll.setWidget(self.image_label)
        layout.addWidget(self.scroll)
        self.scroll.viewport().installEventFilter(self)
        QTimer.singleShot(0, self.update_scaled_preview)

    def update_scaled_preview(self):
        if self.source_pixmap.isNull():
            return
        size = self.scroll.viewport().size()
        if size.width() <= 0 or size.height() <= 0:
            return
        self.image_label.setPixmap(self.source_pixmap.scaled(
            size, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))

    def eventFilter(self, watched, event):
        if watched is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
            self.update_scaled_preview()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_scaled_preview()
TRACEBACK_LINE = re.compile(r'^\s*File "(.+?)", line (\d+)')

ERROR_HELP = {
    "SyntaxError": "Python couldn't understand this line. Look for a missing colon, bracket or quote, here or just above.",
    "IndentationError": "The spacing at the start of a line is off. Lines in the same block need the same indentation.",
    "TabError": "Tabs and spaces are mixed in the indentation. Use spaces only.",
    "NameError": "You used a name Python doesn't know yet. Check the spelling, and define or import it first.",
    "UnboundLocalError": "A function uses a variable before giving it a value.",
    "TypeError": "A value has the wrong type for this operation, or a function got the wrong arguments.",
    "ValueError": "The type is right but the value isn't usable, such as int('hello').",
    "IndexError": "You asked for a position past the end of a list or string. Counting starts at 0.",
    "KeyError": "That key isn't in the dictionary. Check it with 'in' or use .get().",
    "AttributeError": "This object has no attribute or method with that name. Check the spelling and the object's type.",
    "ModuleNotFoundError": "Python can't find that module. Check the name, or install its package in the Package Manager.",
    "ImportError": "The import failed. The name may not exist in that module, or one of your files may share its name.",
    "FileNotFoundError": "No file exists at that path. Check the name and the folder your script runs in.",
    "PermissionError": "The system won't allow access. The file may be open elsewhere or be in a protected folder.",
    "ZeroDivisionError": "You divided by zero. Check the divisor first.",
    "RecursionError": "A function kept calling itself. Make sure it has a stopping condition.",
    "EOFError": "input() reached the end of the input without receiving a line.",
}


def explain_error(stderr_text):
    """Return a plain-English hint for the last recognised exception, or None."""
    for line in reversed(stderr_text.splitlines()):
        match = re.match(r"^(\w+)(?::|$)", line)
        if match and match.group(1) in ERROR_HELP:
            return f"{match.group(1)}: {ERROR_HELP[match.group(1)]}"
    return None


# Runs inside the external window and keeps it open after the script ends.
EXTERNAL_RUNNER = """import subprocess, sys
try:
    code = subprocess.call([sys.executable, sys.argv[1]])
except KeyboardInterrupt:
    code = "interrupted"
try:
    input(f"\\nFinished (exit code {code}). Press Enter to close...")
except (EOFError, KeyboardInterrupt):
    pass
"""


# Shown to the user under "Show Details", then written to disk and run.
SETUP_BAT = r'''@echo off
setlocal
title PyForge Setup
set "URL=https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.14.11%%2B20261215-x86_64-pc-windows-msvc-install_only.tar.gz"
set "HASH=39653187e85c3a2adb2367e20129da5f8a643625ff2d4b39296d865d9ce088e9"
set "ARCHIVE=%TEMP%\pyforge-python.tar.gz"

if defined PYFORGE_PYTHON goto packages
set "PYFORGE_PYTHON=%PYFORGE_RUNTIME%\python\python.exe"
if exist "%PYFORGE_PYTHON%" goto packages

echo Downloading Python...
"%SystemRoot%\System32\curl.exe" -L --fail -o "%ARCHIVE%" "%URL%"
if errorlevel 1 goto failed
certutil -hashfile "%ARCHIVE%" SHA256 | findstr /i /x "%HASH%" >nul
if errorlevel 1 goto badhash
if not exist "%PYFORGE_RUNTIME%" mkdir "%PYFORGE_RUNTIME%"
echo Extracting Python...
"%SystemRoot%\System32\tar.exe" -xf "%ARCHIVE%" -C "%PYFORGE_RUNTIME%"
if errorlevel 1 goto failed
del "%ARCHIVE%"

:packages
echo Installing Ruff and PyInstaller...
"%PYFORGE_PYTHON%" -m pip install ruff pyinstaller
if errorlevel 1 goto failed
echo.
echo Setup finished.
pause
exit /b 0

:badhash
echo The download failed its security check and was not used.
del "%ARCHIVE%"
:failed
echo.
echo Setup did not finish. See the messages above.
pause
exit /b 1
'''


class FindReplaceDialog(QDialog):
    def __init__(self, ide):
        super().__init__(ide)
        self.ide = ide
        self.setWindowTitle("Find and Replace")
        layout = QFormLayout(self)
        self.find_input = QLineEdit()
        self.replace_input = QLineEdit()
        self.match_case = QCheckBox("Match case")
        layout.addRow("Find", self.find_input)
        layout.addRow("Replace with", self.replace_input)
        layout.addRow("", self.match_case)
        row = QHBoxLayout()
        for text, slot in (("Find Next", self.find_next), ("Replace", self.replace_one),
                           ("Replace All", self.replace_all)):
            button = QPushButton(text)
            button.setAutoDefault(text == "Find Next")
            button.clicked.connect(lambda _checked=False, action=slot: action())
            row.addWidget(button)
        layout.addRow(row)
        self.message = QLabel("")
        layout.addRow(self.message)

    def _find(self, editor, wrap=True, line=-1, index=-1):
        return editor.findFirst(self.find_input.text(), False, self.match_case.isChecked(),
                                False, wrap, True, line, index)

    def find_next(self):
        editor = self.ide.current_editor()
        if not editor or not self.find_input.text():
            return
        self.message.setText("" if self._find(editor) else "No matches.")

    def replace_one(self):
        editor = self.ide.current_editor()
        query = self.find_input.text()
        if not editor or not query:
            return
        selected = editor.selectedText()
        same = selected == query if self.match_case.isChecked() else selected.lower() == query.lower()
        if same:
            editor.replaceSelectedText(self.replace_input.text())
        self.find_next()

    def replace_all(self):
        editor = self.ide.current_editor()
        if not editor or not self.find_input.text():
            return
        count = 0
        editor.beginUndoAction()
        found = self._find(editor, wrap=False, line=0, index=0)
        while found:
            editor.replace(self.replace_input.text())
            count += 1
            found = editor.findNext()
        editor.endUndoAction()
        self.message.setText(f"Replaced {count} match(es).")


class CodeEditorTab(QsciScintilla):
    """Single editor tab with QScintilla, switchable themes, Jedi autocomplete, and Ruff linting."""
    def __init__(self, file_path=None, theme_name="GitHub Dark", font_size=11, tab_width=4, font_family="Consolas", parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.editor_font_size = font_size
        self.editor_tab_width = tab_width
        self.editor_font_family = font_family
        self.ERROR_INDICATOR = 8
        self.setup_editor(theme_name)

    def setup_editor(self, theme_name="GitHub Dark"):
        font = QFont(self.editor_font_family, self.editor_font_size)
        font.setFixedPitch(True)
        self.setFont(font)
        self.setEolMode(QsciScintilla.EolMode.EolUnix)

        self.lexer = QsciLexerPython()
        self.lexer.setDefaultFont(font)
        self.setLexer(self.lexer)

        # Margins & Caret
        self.setMarginsFont(font)
        self.setMarginType(0, QsciScintilla.MarginType.NumberMargin)
        self.setMarginWidth(0, "000000")
        self.setCaretLineVisible(True)

        # Indentation & Folding
        self.setIndentationsUseTabs(False)
        self.setTabWidth(self.editor_tab_width)
        self.setAutoIndent(True)
        self.setBraceMatching(QsciScintilla.BraceMatch.SloppyBraceMatch)
        self.setMatchedBraceBackgroundColor(QColor("#2ea043"))
        self.setMatchedBraceForegroundColor(QColor("#ffffff"))
        self.setUnmatchedBraceBackgroundColor(QColor("#f85149"))
        self.setUnmatchedBraceForegroundColor(QColor("#ffffff"))
        self.setFolding(QsciScintilla.FoldStyle.BoxedTreeFoldStyle)

        # Autocomplete configuration
        self.setAutoCompletionSource(QsciScintilla.AutoCompletionSource.AcsAPIs)
        self.setAutoCompletionThreshold(2)
        self.setAutoCompletionCaseSensitivity(False)
        self.setAutoCompletionReplaceWord(True)
        self.apis = QsciAPIs(self.lexer)

        # Error Squiggle Indicator (Ruff linting)
        self.indicatorDefine(QsciScintilla.IndicatorStyle.SquiggleIndicator, self.ERROR_INDICATOR)
        self.setIndicatorForegroundColor(QColor("#f85149"), self.ERROR_INDICATOR)

        self.apply_theme(theme_name)

    def apply_theme(self, theme_name):
        theme = THEMES.get(theme_name, THEMES["GitHub Dark"])
        font = QFont(self.editor_font_family, self.editor_font_size)
        font.setFixedPitch(True)

        paper = QColor(theme["panel_bg"])
        fg = QColor(theme["fg"])
        self.lexer.setDefaultPaper(paper)
        self.lexer.setDefaultColor(fg)
        self.lexer.setPaper(paper)

        token_colors = dict(theme["tokens"])
        string_styles = (QsciLexerPython.DoubleQuotedString, QsciLexerPython.SingleQuotedString,
                         QsciLexerPython.TripleSingleQuotedString, QsciLexerPython.TripleDoubleQuotedString)
        fstring_styles = (QsciLexerPython.DoubleQuotedFString, QsciLexerPython.SingleQuotedFString,
                          QsciLexerPython.TripleSingleQuotedFString, QsciLexerPython.TripleDoubleQuotedFString)
        for style_id in string_styles:
            token_colors[style_id] = theme["tokens"]["string_group"]
        for style_id in fstring_styles:
            token_colors[style_id] = theme["tokens"]["fstring_group"]
        for style_id in range(32):
            self.lexer.setFont(font, style_id)
            self.lexer.setPaper(paper, style_id)
            if style_id in token_colors:
                self.lexer.setColor(QColor(token_colors[style_id]), style_id)
            else:
                self.lexer.setColor(fg, style_id)

        self.setMarginsBackgroundColor(QColor(theme["margin_bg"]))
        self.setMarginsForegroundColor(QColor(theme["margin_fg"]))
        self.setCaretForegroundColor(QColor(theme["caret"]))
        self.setCaretLineBackgroundColor(QColor(theme["caret_line"]))
        self.setFoldMarginColors(QColor(theme["margin_bg"]), QColor(theme["margin_bg"]))

    def get_clean_code(self):
        return self.text().replace("\r\n", "\n").replace("\r", "\n")

    def update_jedi_completions(self):
        if not HAS_JEDI:
            return
        line, index = self.getCursorPosition()
        code = self.get_clean_code()
        try:
            script = jedi.Script(code=code, path=self.file_path)
            completions = script.complete(line + 1, index)
            self.apis.clear()
            for comp in completions[:40]:
                self.apis.add(comp.name)
            self.apis.prepare()
        except Exception:
            pass

    def apply_lint_diagnostics(self, diagnostics):
        total_lines = self.lines()
        if total_lines > 0:
            last_line_len = len(self.text(total_lines - 1))
            self.clearIndicatorRange(0, 0, total_lines - 1, last_line_len, self.ERROR_INDICATOR)

        for item in diagnostics:
            loc = item.get("location", {})
            end_loc = item.get("end_location", {})
            start_row = max(0, loc.get("row", 1) - 1)
            start_col = max(0, loc.get("column", 1) - 1)
            end_row = max(start_row, end_loc.get("row", start_row + 1) - 1)
            end_col = max(start_col + 1, end_loc.get("column", start_col + 1) - 1)
            self.fillIndicatorRange(start_row, start_col, end_row, end_col, self.ERROR_INDICATOR)


class PythonIDE(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyForge - Python IDE")
        app_icon_path = os.path.join(APP_RESOURCE_DIR, "assets", "app_icon.jpg")
        self.setWindowIcon(QIcon(app_icon_path))
        self.resize(1340, 840)
        self.settings = QSettings("PyForge", "PyForge")
        legacy_settings = QSettings("PyStudio", "PyStudio")
        for key in ("theme", "editor_font_family", "editor_font_size", "editor_tab_width", "window_geometry",
                    "default_projects_location", "autosave_enabled", "auto_refresh_enabled", "auto_lint_enabled"):
            if not self.settings.contains(key) and legacy_settings.contains(key):
                self.settings.setValue(key, legacy_settings.value(key))
        saved_theme = self.settings.value("theme", "GitHub Dark", type=str)
        self.current_theme_name = saved_theme if saved_theme in THEMES else "GitHub Dark"
        self.editor_font_family = self.settings.value("editor_font_family", "Consolas", type=str)
        self.editor_font_size = self.settings.value("editor_font_size", 11, type=int)
        self.editor_tab_width = self.settings.value("editor_tab_width", 4, type=int)
        self.auto_lint_enabled = self.settings.value("auto_lint_enabled", True, type=bool)
        default_projects = os.path.join(os.path.expanduser("~"), "Documents", "PyForge")
        previous_defaults = (
            os.path.join(os.path.expanduser("~"), "Documents", "PyStudio"),
            os.path.join(os.path.expanduser("~"), "PyStudioProjects"),
        )
        saved_projects = self.settings.value("default_projects_location", default_projects, type=str)
        if not saved_projects or any(
            os.path.normcase(os.path.abspath(saved_projects)) == os.path.normcase(os.path.abspath(old_path))
            for old_path in previous_defaults
        ):
            saved_projects = default_projects
            self.settings.setValue("default_projects_location", default_projects)
        self.default_projects_dir = saved_projects
        self.autosave_enabled = self.settings.value("autosave_enabled", True, type=bool)
        self.auto_refresh_enabled = self.settings.value("auto_refresh_enabled", False, type=bool)
        self.active_project_dir = None
        self.repo_dir = os.getcwd()
        self.session_dir = os.path.join(os.path.expanduser("~"), "Documents", "PyForge", ".session")
        self.workspace_file = os.path.join(self.session_dir, "workspace.json")
        self.workspace_state = self.load_workspace_session()
        self.project_tab_states = self.workspace_state.get("projects", {})
        if not isinstance(self.project_tab_states, dict):
            self.project_tab_states = {}
        self.expanded_project_dirs = set()
        self._restoring_session = True

        self.debounce_timer = QTimer()
        self.debounce_timer.setSingleShot(True)
        self.debounce_timer.setInterval(500)
        self.debounce_timer.timeout.connect(self.on_debounce_trigger)
        self.session_timer = QTimer(self)
        self.session_timer.setSingleShot(True)
        self.session_timer.setInterval(500)
        self.session_timer.timeout.connect(self.save_workspace_session)

        self.run_process = QProcess(self)
        self.run_process.readyReadStandardOutput.connect(
            lambda: self.append_console(self.run_console, self.run_process.readAllStandardOutput())
        )
        self.run_process.readyReadStandardError.connect(self.on_run_stderr)
        self.run_process.finished.connect(self.on_run_finished)
        self.run_process.stateChanged.connect(lambda _state: self.update_stop_button())
        self.run_stderr = ""
        self.run_stopped = False
        self.run_editor = None
        self.last_temp_run_file = None
        self.find_dialog = None

        self.build_process = QProcess(self)
        self.build_process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.build_process.readyReadStandardOutput.connect(
            lambda: self.append_console(self.build_log, self.build_process.readAllStandardOutput())
        )
        self.build_process.finished.connect(self.on_build_step_finished)
        self.build_process.stateChanged.connect(lambda _state: self.update_stop_button())
        self.build_steps = []
        self.build_output_path = ""

        self.lint_process = QProcess(self)
        self.lint_process.finished.connect(self.on_lint_finished)

        self.term_process = QProcess(self)
        self.term_process.readyReadStandardOutput.connect(
            lambda: self.append_console(self.term_output, self.term_process.readAllStandardOutput())
        )
        self.term_process.readyReadStandardError.connect(
            lambda: self.append_console(self.term_output, self.term_process.readAllStandardError())
        )

        self.pip_process = QProcess(self)
        self.pip_process.readyReadStandardOutput.connect(
            lambda: self.append_console(self.pkg_log, self.pip_process.readAllStandardOutput())
        )
        self.pip_process.readyReadStandardError.connect(
            lambda: self.append_console(self.pkg_log, self.pip_process.readAllStandardError())
        )
        self.pip_process.started.connect(self.on_pip_started)
        self.pip_process.finished.connect(self.on_pip_finished)
        self.pip_process.errorOccurred.connect(self.on_pip_error)

        self.git_process = QProcess(self)
        self.git_process.readyReadStandardOutput.connect(
            lambda: self.append_console(self.git_log, self.git_process.readAllStandardOutput())
        )
        self.git_process.readyReadStandardError.connect(
            lambda: self.append_console(self.git_log, self.git_process.readAllStandardError())
        )
        self.git_process.finished.connect(self.on_git_command_finished)

        self.temp_run_file = None
        self.git_pending_commit = None
        self.pending_clone_dir = None
        self.pending_remote_url = None
        self.remote_worker = None
        self.git_status_worker = None
        self.package_worker = None
        self.update_check_worker = None
        self.update_download_worker = None
        self.update_progress_dialog = None
        self.latest_release = None
        self.init_ui()
        saved_geometry = self.settings.value("window_geometry")
        if saved_geometry:
            self.restoreGeometry(saved_geometry)
        self.apply_ui_theme(self.current_theme_name)
        self.populate_interpreters()

        starter_lines = [
            "import sys",
            "",
            "def greet(name: str) -> str:",
            '    return f"Running on {sys.version.split()[0]} — Hello, {name}!"',
            "",
            'if __name__ == "__main__":',
            '    print(greet("Developer"))',
            ""
        ]
        session_project = self.workspace_state.get("active_project")
        restored = bool(session_project and os.path.isdir(session_project))
        if restored:
            self.set_active_project(session_project)
            self.restore_session_layout()
        else:
            self.restore_project_tab_state(None)
            self.restore_session_layout()
        if not self.primary_tabs.count() and not self.secondary_tabs.count():
            self.new_tab(content="\n".join(starter_lines))
        self._restoring_session = False
        self.schedule_session_save()
        self.refresh_git_status()
        QTimer.singleShot(3000, lambda: self.check_for_updates(silent=True))
        QTimer.singleShot(800, self.offer_setup)

    def init_ui(self):
        self.setup_menus_and_toolbar()

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        h_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.drawer_stack = QStackedWidget()

        self.primary_tabs = QTabWidget()
        self.secondary_tabs = QTabWidget()
        self.active_tab_widget = self.primary_tabs
        for pane in (self.primary_tabs, self.secondary_tabs):
            pane.setTabsClosable(False)
            pane.tabCloseRequested.connect(lambda index, tab_widget=pane: self.close_tab(index, tab_widget))
            pane.currentChanged.connect(lambda index, tab_widget=pane: self.on_tab_changed(index, tab_widget))
            pane.installEventFilter(self)
        self.secondary_tabs.hide()

        # Split button at the right end of each tab bar.
        self.split_buttons = []
        icon_dir = os.path.join(APP_RESOURCE_DIR, "assets", "icons")
        icon_path = next((path for path in (os.path.join(icon_dir, name) for name in ("split.svg", "split.png"))
                          if os.path.isfile(path)), None)
        for pane in (self.primary_tabs, self.secondary_tabs):
            button = QToolButton(pane)
            if icon_path:
                button.setIcon(QIcon(icon_path))
            else:
                button.setText("Split")
            button.setCheckable(True)
            button.setAutoRaise(True)
            button.clicked.connect(lambda _checked=False, source=button: self.show_split_menu(source))
            pane.setCornerWidget(button, Qt.Corner.TopRightCorner)
            self.split_buttons.append(button)
        self.update_split_buttons()

        self.bottom_tabs = QTabWidget()
        self.run_console = QPlainTextEdit()
        self.run_console.setReadOnly(True)
        self.run_console.setFont(QFont("Consolas", 10))
        self.run_console.viewport().installEventFilter(self)
        run_widget = QWidget()
        run_layout = QVBoxLayout(run_widget)
        run_layout.setContentsMargins(0, 0, 0, 0)
        run_layout.addWidget(self.run_console)
        self.run_input = QLineEdit()
        self.run_input.setPlaceholderText("Type input for your running script, then press Enter")
        self.run_input.setEnabled(False)
        self.run_input.returnPressed.connect(self.send_run_input)
        run_layout.addWidget(self.run_input)
        self.bottom_tabs.addTab(run_widget, "Output Console")

        term_widget = QWidget()
        term_layout = QVBoxLayout(term_widget)
        self.term_output = QPlainTextEdit()
        self.term_output.setReadOnly(True)
        self.term_output.setFont(QFont("Consolas", 10))
        term_input_row = QHBoxLayout()
        self.term_prompt_lbl = QLabel("$")
        self.term_input = QLineEdit()
        self.term_input.setPlaceholderText("Enter shell command or 'pip install <pkg>'...")
        self.term_input.returnPressed.connect(self.execute_terminal_command)
        term_run_btn = QPushButton("Send")
        term_run_btn.clicked.connect(self.execute_terminal_command)
        term_input_row.addWidget(self.term_prompt_lbl)
        term_input_row.addWidget(self.term_input)
        term_input_row.addWidget(term_run_btn)
        term_layout.addWidget(self.term_output)
        term_layout.addLayout(term_input_row)
        self.bottom_tabs.addTab(term_widget, "Command Prompt")
        self.problems_list = QListWidget()
        self.problems_list.itemDoubleClicked.connect(self.jump_to_problem)
        self.bottom_tabs.addTab(self.problems_list, "Problems (Ruff)")
        self.build_log = QPlainTextEdit()
        self.build_log.setReadOnly(True)
        self.build_log.setFont(QFont("Consolas", 10))
        self.bottom_tabs.addTab(self.build_log, "Build")

        output_panel = QWidget()
        output_layout = QVBoxLayout(output_panel)
        output_layout.setContentsMargins(8, 8, 8, 8)
        output_header = QHBoxLayout()
        output_header.addWidget(QLabel("<b>Output</b>"))
        output_header.addStretch()
        clear_output_btn = QPushButton("Clear")
        clear_output_btn.setToolTip("Clear console output and Ruff problems")
        clear_output_btn.clicked.connect(self.clear_output)
        close_output_btn = QPushButton("✕")
        close_output_btn.setToolTip("Hide the output panel (View menu to show it again)")
        close_output_btn.clicked.connect(lambda: self.toggle_output(False))
        output_header.addWidget(clear_output_btn)
        output_header.addWidget(close_output_btn)
        output_layout.addLayout(output_header)
        output_layout.addWidget(self.bottom_tabs)
        self.output_panel = output_panel

        pkg_panel = QWidget()
        pkg_layout = QVBoxLayout(pkg_panel)
        pkg_layout.setContentsMargins(8, 8, 8, 8)
        pkg_layout.addWidget(QLabel("<b>Package Manager (PyPI)</b>"))
        search_row = QHBoxLayout()
        self.pkg_search_input = QLineEdit()
        self.pkg_search_input.setPlaceholderText("Look up package name (e.g., requests)")
        self.pkg_search_input.returnPressed.connect(self.search_pypi)
        search_btn = QPushButton("Look Up")
        search_btn.clicked.connect(self.search_pypi)
        search_row.addWidget(self.pkg_search_input)
        search_row.addWidget(search_btn)
        pkg_layout.addLayout(search_row)

        self.package_tabs = QTabWidget()
        available_panel = QWidget()
        available_layout = QVBoxLayout(available_panel)
        self.pkg_search_results = QListWidget()
        self.pkg_search_results.itemDoubleClicked.connect(lambda _item: self.install_selected_package())
        available_layout.addWidget(self.pkg_search_results)
        self.package_tabs.addTab(available_panel, "Available")
        installed_panel = QWidget()
        installed_layout = QVBoxLayout(installed_panel)
        self.installed_pkg_list = QListWidget()
        installed_layout.addWidget(self.installed_pkg_list)
        self.package_tabs.addTab(installed_panel, "Installed")
        pkg_layout.addWidget(self.package_tabs)
        pkg_actions = QHBoxLayout()
        self.install_btn = QPushButton("Install Selected")
        self.install_btn.setStyleSheet("background-color: #238636; color: white; font-weight: bold;")
        self.install_btn.clicked.connect(self.install_selected_package)
        self.uninstall_btn = QPushButton("Uninstall Selected")
        self.uninstall_btn.clicked.connect(self.uninstall_selected_package)
        refresh_pkg_btn = QPushButton("Refresh")
        refresh_pkg_btn.clicked.connect(self.refresh_installed_packages)
        pkg_actions.addWidget(self.install_btn)
        pkg_actions.addWidget(self.uninstall_btn)
        pkg_actions.addWidget(refresh_pkg_btn)
        pkg_layout.addLayout(pkg_actions)
        self.pkg_status_label = QLabel("Ready")
        pkg_layout.addWidget(self.pkg_status_label)
        self.pkg_log = QPlainTextEdit()
        self.pkg_log.setReadOnly(True)
        self.pkg_log.setMaximumHeight(110)
        self.pkg_log.setFont(QFont("Consolas", 9))
        pkg_layout.addWidget(self.pkg_log)
        self.featured_package_names = ["requests", "numpy", "pandas", "matplotlib", "Pillow", "PyYAML", "rich", "pytest", "ruff", "httpx", "flask", "fastapi", "django", "beautifulsoup4", "python-dateutil"]
        self.populate_available_packages(set())
        self.packages_page_index = self.drawer_stack.addWidget(pkg_panel)

        file_panel = QWidget()
        file_layout = QVBoxLayout(file_panel)
        file_layout.setContentsMargins(8, 8, 8, 8)
        file_header = QHBoxLayout()
        file_header.addWidget(QLabel("<b>Files</b>"))
        file_header.addStretch()
        self.file_actions_btn = QToolButton()
        self.file_actions_btn.setText("Actions")
        self.file_actions_btn.setToolTip("New, open, save, project, and import actions")
        self.file_actions_btn.setMenu(self.file_actions_menu)
        self.file_actions_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.project_new_file_btn = QPushButton("+ New File")
        self.project_new_file_btn.setToolTip("Create a file in the active project and open it")
        self.project_new_file_btn.setMinimumWidth(92)
        self.project_new_file_btn.clicked.connect(self.create_project_file)
        choose_folder_btn = QPushButton("Open Folder")
        choose_folder_btn.clicked.connect(self.choose_file_manager_folder)
        file_header.addWidget(self.file_actions_btn)
        choose_folder_btn.setToolTip("Choose the project folder shown in Files")
        choose_folder_btn.setMinimumWidth(96)
        file_header.addWidget(self.project_new_file_btn)
        file_header.addWidget(choose_folder_btn)
        file_layout.addLayout(file_header)
        self.file_model = QFileSystemModel(self)
        self.file_model.setRootPath(os.getcwd())
        self.file_tree = QTreeView()
        self.file_tree.setModel(self.file_model)
        self.file_tree.setHeaderHidden(True)
        for column in (1, 2, 3):
            self.file_tree.setColumnHidden(column, True)
        self.file_tree.setRootIndex(self.file_model.index(os.getcwd()))
        self.file_tree.setSortingEnabled(True)
        self.file_tree.doubleClicked.connect(self.open_file_manager_item)
        self.file_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_tree.customContextMenuRequested.connect(self.show_file_context_menu)
        self.file_tree.expanded.connect(self.on_project_tree_expanded)
        self.file_tree.collapsed.connect(self.on_project_tree_collapsed)
        file_layout.addWidget(self.file_tree)
        self.project_drawer_tabs = QTabWidget()
        self.project_drawer_tabs.addTab(file_panel, "Project Files")
        projects_page = QWidget()
        projects_layout = QVBoxLayout(projects_page)
        projects_layout.setContentsMargins(8, 8, 8, 8)
        projects_header = QHBoxLayout()
        self.project_new_btn = QPushButton("+ New Project")
        self.project_new_btn.clicked.connect(self.new_project)
        self.project_open_btn = QPushButton("Open")
        self.project_open_btn.clicked.connect(self.open_selected_project)
        projects_header.addWidget(self.project_new_btn)
        projects_header.addWidget(self.project_open_btn)
        projects_layout.addLayout(projects_header)
        self.projects_list = QListWidget()
        self.projects_list.itemDoubleClicked.connect(lambda _item: self.open_selected_project())
        projects_layout.addWidget(self.projects_list)
        self.project_drawer_tabs.addTab(projects_page, "Projects")
        self.project_drawer_tabs.currentChanged.connect(self.on_project_drawer_tab_changed)
        self.refresh_projects_list()
        self.files_page_index = self.drawer_stack.addWidget(self.project_drawer_tabs)
        # --- Tab 2: Git / GitHub Source Control ---
        git_panel = QWidget()
        git_layout = QVBoxLayout(git_panel)
        git_layout.setContentsMargins(8, 8, 8, 8)

        folder_row = QHBoxLayout()
        self.git_folder_label = QLabel(f"<b>Repo:</b> {os.path.basename(self.repo_dir)}")
        self.git_folder_label.setToolTip(self.repo_dir)
        choose_repo_btn = QPushButton("Folder...")
        choose_repo_btn.clicked.connect(self.choose_git_folder)
        init_repo_btn = QPushButton("git init")
        init_repo_btn.clicked.connect(lambda: self.run_git_cmd(["init"]))
        folder_row.addWidget(self.git_folder_label)
        folder_row.addStretch()
        folder_row.addWidget(choose_repo_btn)
        folder_row.addWidget(init_repo_btn)
        git_layout.addLayout(folder_row)

        self.git_branch_label = QLabel("Branch: (checking...)")
        git_layout.addWidget(self.git_branch_label)

        remote_row = QHBoxLayout()
        self.git_remote_input = QLineEdit()
        self.git_remote_input.setPlaceholderText("GitHub HTTPS URL (https://github.com/user/repo.git)")
        set_remote_btn = QPushButton("Set Origin")
        set_remote_btn.clicked.connect(self.set_git_remote)
        clone_btn = QPushButton("Clone")
        clone_btn.clicked.connect(self.clone_github_repo)
        remote_row.addWidget(self.git_remote_input)
        remote_row.addWidget(set_remote_btn)
        remote_row.addWidget(clone_btn)
        git_layout.addLayout(remote_row)

        status_header = QHBoxLayout()
        status_header.addWidget(QLabel("<b>Changed Files:</b>"))
        refresh_git_btn = QPushButton("Refresh")
        refresh_git_btn.clicked.connect(self.refresh_git_status)
        stage_all_btn = QPushButton("Stage All (git add .)")
        stage_all_btn.clicked.connect(lambda: self.run_git_cmd(["add", "."]))
        status_header.addStretch()
        status_header.addWidget(refresh_git_btn)
        status_header.addWidget(stage_all_btn)
        git_layout.addLayout(status_header)

        self.git_status_list = QListWidget()
        self.git_status_list.setMaximumHeight(140)
        git_layout.addWidget(self.git_status_list)

        self.git_commit_input = QLineEdit()
        self.git_commit_input.setPlaceholderText("Commit message...")
        self.git_commit_input.returnPressed.connect(self.git_commit)
        git_layout.addWidget(self.git_commit_input)

        git_btns = QHBoxLayout()
        commit_btn = QPushButton("Commit")
        commit_btn.setStyleSheet("background-color: #238636; color: white; font-weight: bold;")
        commit_btn.clicked.connect(self.git_commit)
        pull_btn = QPushButton("Pull")
        pull_btn.clicked.connect(lambda: self.run_git_cmd(["pull"]))
        push_btn = QPushButton("Push to GitHub")
        push_btn.setStyleSheet("background-color: #1f6feb; color: white; font-weight: bold;")
        push_btn.clicked.connect(lambda: self.run_git_cmd(["push", "-u", "origin", "HEAD"]))
        git_btns.addWidget(commit_btn)
        git_btns.addWidget(pull_btn)
        git_btns.addWidget(push_btn)
        git_layout.addLayout(git_btns)

        git_layout.addWidget(QLabel("<b>Git Output:</b>"))
        self.git_log = QPlainTextEdit()
        self.git_log.setReadOnly(True)
        self.git_log.setFont(QFont("Consolas", 9))
        git_layout.addWidget(self.git_log)

        self.git_page_index = self.drawer_stack.addWidget(git_panel)

        self.drawer_container = QWidget()
        drawer_layout = QVBoxLayout(self.drawer_container)
        drawer_layout.setContentsMargins(0, 0, 0, 0)
        drawer_header = QHBoxLayout()
        self.drawer_title = QLabel("Projects")
        self.drawer_title.setStyleSheet("font-weight: bold; padding: 4px 6px;")
        drawer_close_btn = QPushButton(chr(10005))
        drawer_close_btn.setToolTip("Hide the left drawer")
        drawer_close_btn.setFixedWidth(30)
        drawer_close_btn.clicked.connect(lambda: self.toggle_sidebar(False))
        drawer_header.addWidget(self.drawer_title)
        drawer_header.addStretch()
        drawer_header.addWidget(drawer_close_btn)
        drawer_layout.addLayout(drawer_header)
        drawer_layout.addWidget(self.drawer_stack)
        self.sidebar_panel = self.drawer_container

        activity_bar = QWidget()
        activity_bar.setObjectName("activityBar")
        activity_bar.setFixedWidth(58)
        activity_layout = QVBoxLayout(activity_bar)
        activity_layout.setContentsMargins(4, 6, 4, 6)
        activity_layout.setSpacing(5)
        self.save_activity_btn = QPushButton("💾")
        self.save_activity_btn.setToolTip("Save active file (Ctrl+S)")
        self.save_activity_btn.setFixedSize(48, 42)
        self.save_activity_btn.clicked.connect(self.save_file)
        activity_layout.addWidget(self.save_activity_btn)
        self.projects_activity_btn = QPushButton("📁")
        self.projects_activity_btn.setToolTip("Projects / Files")
        self.projects_activity_btn.setFixedSize(48, 42)
        self.projects_activity_btn.setCheckable(True)
        self.projects_activity_btn.clicked.connect(self.toggle_projects_drawer)
        activity_layout.addWidget(self.projects_activity_btn)
        self.packages_activity_btn = QPushButton("📦")
        self.packages_activity_btn.setToolTip("Packages")
        self.packages_activity_btn.setFixedSize(48, 42)
        self.packages_activity_btn.setCheckable(True)
        self.packages_activity_btn.clicked.connect(lambda: self.show_drawer_page(self.packages_page_index, "Packages"))
        activity_layout.addWidget(self.packages_activity_btn)
        self.output_activity_btn = QPushButton("▣")
        self.output_activity_btn.setToolTip("Show or hide Output, terminal, and problems")
        self.output_activity_btn.setFixedSize(48, 42)
        self.output_activity_btn.setCheckable(True)
        self.output_activity_btn.setChecked(False)
        self.output_activity_btn.clicked.connect(self.toggle_output)
        activity_layout.addWidget(self.output_activity_btn)
        self.git_activity_btn = QPushButton("⌘")
        self.git_activity_btn.setToolTip("Git / GitHub")
        self.git_activity_btn.setFixedSize(48, 42)
        self.git_activity_btn.setCheckable(True)
        self.git_activity_btn.clicked.connect(lambda: self.show_drawer_page(self.git_page_index, "Git / GitHub"))
        activity_layout.addWidget(self.git_activity_btn)
        activity_layout.addStretch()
        self.settings_activity_btn = QPushButton("⚙")
        self.settings_activity_btn.setToolTip("Settings")
        self.settings_activity_btn.setFixedSize(48, 42)
        self.settings_activity_btn.clicked.connect(self.open_settings_dialog)
        activity_layout.addWidget(self.settings_activity_btn)
        self.activity_icon_buttons = {
            "save": self.save_activity_btn,
            "projects": self.projects_activity_btn,
            "packages": self.packages_activity_btn,
            "output": self.output_activity_btn,
            "git": self.git_activity_btn,
            "settings": self.settings_activity_btn,
        }
        self.activity_icon_fallbacks = {
            "save": "💾", "projects": "📁", "packages": "📦",
            "output": "▣", "git": "⌘", "settings": "⚙",
        }
        for button in self.activity_icon_buttons.values():
            button.setIconSize(QSize(24, 24))
        self.refresh_activity_icons()
        self.editor_pane_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.editor_pane_splitter.addWidget(self.primary_tabs)
        self.editor_pane_splitter.addWidget(self.secondary_tabs)
        self.editor_pane_splitter.setCollapsible(0, False)
        self.editor_pane_splitter.setCollapsible(1, True)
        self.editor_pane_splitter.setSizes([600, 600])
        self.editor_vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        self.editor_vertical_splitter.addWidget(self.editor_pane_splitter)
        self.editor_vertical_splitter.addWidget(self.output_panel)
        self.editor_vertical_splitter.setCollapsible(0, False)
        self.editor_vertical_splitter.setCollapsible(1, True)
        self.editor_vertical_splitter.setSizes([650, 220])
        self.output_panel.hide()
        h_splitter.addWidget(activity_bar)
        h_splitter.addWidget(self.drawer_container)
        h_splitter.addWidget(self.editor_vertical_splitter)
        h_splitter.setCollapsible(0, False)
        h_splitter.setCollapsible(1, True)
        h_splitter.setSizes([58, 320, 960])
        h_splitter.setStretchFactor(2, 1)
        self.editor_splitter = h_splitter
        main_layout.addWidget(h_splitter)
        self.drawer_stack.setCurrentIndex(self.files_page_index)
        self.drawer_container.hide()
        self.toggle_sidebar(False)
        self.update_save_activity_button()
    def toggle_sidebar(self, visible=None):
        visible = not self.sidebar_panel.isVisible() if visible is None else bool(visible)
        self.sidebar_panel.setVisible(visible)
        self.sidebar_toggle_action.blockSignals(True)
        self.sidebar_toggle_action.setChecked(visible)
        self.sidebar_toggle_action.setText("Hide Sidebar" if visible else "Show Sidebar")
        self.sidebar_toggle_action.blockSignals(False)
        page_index = self.drawer_stack.currentIndex()
        active_button = None
        if visible:
            active_button = (
                self.projects_activity_btn if page_index == self.files_page_index else
                self.packages_activity_btn if page_index == self.packages_page_index else
                self.git_activity_btn if page_index == self.git_page_index else None
            )
        for button in (self.projects_activity_btn, self.packages_activity_btn, self.git_activity_btn):
            button.setChecked(button is active_button)
    def set_output_action(self, visible):
        visible = bool(visible)
        self.output_toggle_action.blockSignals(True)
        self.output_toggle_action.setChecked(visible)
        self.output_toggle_action.setText("Hide Output" if visible else "Show Output")
        self.output_toggle_action.blockSignals(False)
        self.output_activity_btn.blockSignals(True)
        self.output_activity_btn.setChecked(visible)
        self.output_activity_btn.blockSignals(False)

    def toggle_output(self, visible=None):
        visible = not self.output_panel.isVisible() if visible is None else bool(visible)
        self.output_panel.setVisible(visible)
        self.set_output_action(visible)
    def show_drawer_page(self, page_index, title):
        self.drawer_stack.setCurrentIndex(page_index)
        self.drawer_title.setText(title)
        active_button = (
            self.projects_activity_btn if page_index == self.files_page_index else
            self.packages_activity_btn if page_index == self.packages_page_index else
            self.git_activity_btn if page_index == self.git_page_index else None
        )
        for button in (self.projects_activity_btn, self.packages_activity_btn, self.git_activity_btn):
            button.setChecked(button is active_button)
        self.sidebar_panel.show()
        self.toggle_sidebar(True)

    def clear_output(self):
        self.run_console.clear()
        self.term_output.clear()
        self.problems_list.clear()
        self.pkg_log.clear()
        self.git_log.clear()
        self.build_log.clear()

    def choose_file_manager_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose Project Folder", self.file_model.rootPath())
        if folder:
            self.set_active_project(folder)
            self.show_drawer_page(self.files_page_index, "Projects")

    def open_file_manager_item(self, index):
        path = self.file_model.filePath(index)
        if os.path.isfile(path):
            self.open_file_path(path)
    def toggle_projects_drawer(self):
        if self.sidebar_panel.isVisible() and self.drawer_stack.currentIndex() == self.files_page_index:
            self.toggle_sidebar(False)
        else:
            self.project_drawer_tabs.setCurrentIndex(0)
            self.refresh_projects_list()
            self.show_drawer_page(self.files_page_index, "Projects")

    def on_project_drawer_tab_changed(self, index):
        if index == 1:
            self.refresh_projects_list()

    def refresh_projects_list(self):
        if not hasattr(self, "projects_list"):
            return
        self.projects_list.clear()
        try:
            os.makedirs(self.default_projects_dir, exist_ok=True)
            entries = sorted(os.scandir(self.default_projects_dir), key=lambda entry: entry.name.casefold())
            for entry in entries:
                if entry.is_dir():
                    item = QListWidgetItem(entry.name)
                    item.setData(Qt.ItemDataRole.UserRole, entry.path)
                    item.setToolTip(entry.path)
                    self.projects_list.addItem(item)
        except OSError as exc:
            self.status_label.setText(f"Could not list projects: {exc}")

    def open_selected_project(self):
        item = self.projects_list.currentItem()
        if item is None:
            return
        self.open_project_folder(item.data(Qt.ItemDataRole.UserRole))

    def open_project_folder(self, project_dir):
        if not project_dir or not os.path.isdir(project_dir):
            return
        self.set_active_project(project_dir)
        self.project_drawer_tabs.setCurrentIndex(0)
        self.show_drawer_page(self.files_page_index, "Projects")
        main_path = os.path.join(project_dir, "main.py")
        if os.path.isfile(main_path):
            self.open_file_path(main_path)
        self.refresh_projects_list()

    def create_project_file(self):
        project_dir = getattr(self, "active_project_dir", None)
        if not project_dir or not os.path.isdir(project_dir):
            QMessageBox.information(self, "New File", "Open or create a project first.")
            return
        target_dir = project_dir
        index = self.file_tree.currentIndex()
        if index.isValid():
            selected_path = self.file_model.filePath(index)
            target_dir = selected_path if os.path.isdir(selected_path) else os.path.dirname(selected_path)
        name, accepted = QInputDialog.getText(self, "New File", "File name:", text="untitled.py")
        name = name.strip()
        if not accepted or not name:
            return
        if os.path.basename(name) != name or any(ch in name for ch in '<>:"/\\|?*'):
            QMessageBox.warning(self, "New File", "Enter a file name without path separators or reserved characters.")
            return
        if not os.path.splitext(name)[1]:
            name += ".py"
        path = os.path.join(target_dir, name)
        if os.path.exists(path):
            QMessageBox.warning(self, "New File", f"A file named {name} already exists in this folder.")
            return
        try:
            os.makedirs(target_dir, exist_ok=True)
            with open(path, "x", encoding="utf-8", newline="\n"):
                pass
        except OSError as exc:
            QMessageBox.critical(self, "New File", f"Could not create file:\n{exc}")
            return
        self.file_model.setRootPath(self.active_project_dir)
        self.file_tree.setRootIndex(self.file_model.index(self.active_project_dir))
        self.new_tab(file_path=path, content="")
        self.status_label.setText(f"Created {path}")

    def activity_icon_path(self, icon_name):
        icon_dir = getattr(self, "activity_icon_dir", None)
        if not icon_dir:
            return None
        path = os.path.join(icon_dir, f"{icon_name}.png")
        return path if os.path.isfile(path) else None

    def set_activity_icon(self, key, icon_name):
        button = self.activity_icon_buttons[key]
        path = self.activity_icon_path(icon_name)
        button.setIconSize(QSize(24, 24))
        if path:
            button.setIcon(QIcon(path))
            button.setText("")
        else:
            button.setIcon(QIcon())
            button.setText(self.activity_icon_fallbacks[key])

    def refresh_activity_icons(self, theme_name=None):
        self.activity_icon_dir = os.path.join(APP_RESOURCE_DIR, "assets", "icons")
        current_theme = theme_name or self.current_theme_name
        icon_names = {
            "projects": "projects",
            "packages": "packages",
            "output": "output",
            "git": "git_light" if current_theme == "IDLE Classic" else "git_dark",
            "settings": "settings",
        }
        for key, icon_name in icon_names.items():
            self.set_activity_icon(key, icon_name)
        self.update_save_activity_button()

    def update_save_activity_button(self):
        if not hasattr(self, "save_activity_btn"):
            return
        index = self.tabs.currentIndex() if hasattr(self, "tabs") else -1
        dirty = index >= 0 and self.tab_is_dirty(index)
        if hasattr(self, "activity_icon_buttons"):
            self.set_activity_icon("save", "unsaved" if dirty else "saved")
        self.save_activity_btn.setToolTip(
            "Unsaved changes — click to save" if dirty else "File saved / clean — click to save"
        )
        self.save_activity_btn.style().unpolish(self.save_activity_btn)
        self.save_activity_btn.style().polish(self.save_activity_btn)
    def open_settings_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("PyForge Settings")
        form = QFormLayout(dialog)
        theme_box = QComboBox()
        theme_box.addItems(list(THEMES.keys()))
        theme_box.setCurrentText(self.current_theme_name)
        font_family_box = QFontComboBox()
        font_family_box.setCurrentFont(QFont(self.editor_font_family))
        font_box = QSpinBox()
        font_box.setRange(8, 32)
        font_box.setValue(self.editor_font_size)
        width_box = QSpinBox()
        width_box.setRange(2, 12)
        width_box.setValue(self.editor_tab_width)
        auto_refresh = QCheckBox("Run the script after edits")
        auto_refresh.setChecked(self.auto_refresh_enabled)
        auto_lint = QCheckBox("Run Ruff linting automatically")
        auto_lint.setChecked(self.auto_lint_enabled)
        autosave = QCheckBox("Automatically save modified files that already have a path")
        autosave.setChecked(self.autosave_enabled)
        location_input = QLineEdit(self.default_projects_dir)
        browse_location_btn = QPushButton("Browse...")
        location_row = QWidget(dialog)
        location_layout = QHBoxLayout(location_row)
        location_layout.setContentsMargins(0, 0, 0, 0)
        location_layout.addWidget(location_input)
        location_layout.addWidget(browse_location_btn)
        browse_location_btn.clicked.connect(
            lambda: location_input.setText(QFileDialog.getExistingDirectory(
                dialog, "Default Projects Location", location_input.text() or os.path.expanduser("~")
            ) or location_input.text())
        )
        form.addRow("Theme", theme_box)
        form.addRow("Editor font family", font_family_box)
        form.addRow("Editor font size", font_box)
        form.addRow("Tab width", width_box)
        form.addRow("Auto-Refresh", auto_refresh)
        form.addRow("Auto-Lint", auto_lint)
        form.addRow("Autosave", autosave)
        form.addRow("Default Projects Location", location_row)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        location = os.path.abspath(os.path.expanduser(location_input.text().strip()))
        if not location:
            QMessageBox.warning(self, "Settings", "Choose a default projects folder.")
            return
        if os.path.exists(location) and not os.path.isdir(location):
            QMessageBox.warning(self, "Settings", "The default projects location must be a folder.")
            return
        self.default_projects_dir = location
        self.autosave_enabled = autosave.isChecked()
        self.auto_refresh_enabled = auto_refresh.isChecked()
        self.auto_lint_enabled = auto_lint.isChecked()
        self.settings.setValue("default_projects_location", self.default_projects_dir)
        self.settings.setValue("autosave_enabled", self.autosave_enabled)
        self.settings.setValue("auto_refresh_enabled", self.auto_refresh_enabled)
        self.settings.setValue("auto_lint_enabled", self.auto_lint_enabled)
        self.editor_font_family = font_family_box.currentFont().family()
        self.editor_font_size = font_box.value()
        self.editor_tab_width = width_box.value()
        self.settings.setValue("editor_font_family", self.editor_font_family)
        self.settings.setValue("editor_font_size", self.editor_font_size)
        self.settings.setValue("editor_tab_width", self.editor_tab_width)
        self.on_theme_changed(theme_box.currentText())
        for pane in self.all_tab_widgets():
            for index in range(pane.count()):
                editor = pane.widget(index)
                if isinstance(editor, CodeEditorTab):
                    editor.editor_font_family = self.editor_font_family
                    editor.editor_font_size = self.editor_font_size
                    editor.editor_tab_width = self.editor_tab_width
                    font = QFont(self.editor_font_family, self.editor_font_size)
                    editor.setFont(font)
                    editor.setMarginsFont(font)
                    editor.lexer.setDefaultFont(font)
                    editor.setTabWidth(self.editor_tab_width)
                    editor.apply_theme(self.current_theme_name)
        self.settings.sync()
        self.schedule_session_save()
    def new_project(self):
        name, accepted = QInputDialog.getText(self, "New Project", "Project name:")
        name = name.strip()
        if not accepted or not name:
            return
        if name in (".", "..") or os.path.basename(name) != name or any(ch in name for ch in '<>:"/\\|?*'):
            QMessageBox.warning(self, "New Project", "Choose a simple folder name without path separators or reserved characters.")
            return
        project_dir = os.path.join(self.default_projects_dir, name)
        if os.path.exists(project_dir):
            QMessageBox.information(self, "Project Already Exists", f"A project named ‘{name}’ already exists here:\n{project_dir}")
            return
        try:
            os.makedirs(os.path.join(project_dir, "src"), exist_ok=False)
            os.makedirs(os.path.join(project_dir, "assets"), exist_ok=True)
            main_path = os.path.join(project_dir, "main.py")
            readme_path = os.path.join(project_dir, "README.md")
            with open(main_path, "w", encoding="utf-8", newline="\n") as f:
                f.write('"""Application entry point."""\n\n\ndef main():\n    print("Hello, world!")\n\n\nif __name__ == "__main__":\n    main()\n')
            with open(readme_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(f"# {name}\n\nA Python project created with PyForge.\n")
            self.set_active_project(project_dir)
            self.refresh_projects_list()
            self.project_drawer_tabs.setCurrentIndex(0)
            self.open_file_path(main_path)
            self.show_drawer_page(self.files_page_index, "Projects")
        except OSError as exc:
            QMessageBox.critical(self, "New Project", f"Could not create project:\n{exc}")
    def path_is_within(self, path, root):
        try:
            return os.path.commonpath((os.path.abspath(path), os.path.abspath(root))).casefold() == os.path.abspath(root).casefold()
        except (ValueError, OSError):
            return False

    def project_state_key(self, project_dir):
        return os.path.normcase(os.path.abspath(project_dir)) if project_dir else "__no_project__"

    def load_workspace_session(self):
        try:
            with open(self.workspace_file, "r", encoding="utf-8") as session_file:
                state = json.load(session_file)
            return state if isinstance(state, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def capture_pane_state(self, pane):
        tabs = []
        for index in range(pane.count()):
            widget = pane.widget(index)
            file_path = getattr(widget, "file_path", None)
            entry = {
                "file_path": file_path,
                "title": pane.tabText(index).rstrip("*"),
                "dirty": pane.tabText(index).endswith("*"),
                "kind": "image" if isinstance(widget, ImagePreview) else "code",
                "content": widget.get_clean_code() if isinstance(widget, CodeEditorTab) else None,
            }
            if isinstance(widget, CodeEditorTab):
                line, column = widget.getCursorPosition()
                entry["cursor"] = [line, column]
                try:
                    entry["scroll_line"] = widget.firstVisibleLine()
                except Exception:
                    entry["scroll_line"] = 0
            tabs.append(entry)
        return {"tabs": tabs, "current": pane.currentIndex()}

    def save_project_tab_state(self):
        key = self.project_state_key(self.active_project_dir)
        self.project_tab_states[key] = {
            "project_dir": self.active_project_dir,
            "panes": [self.capture_pane_state(pane) for pane in self.all_tab_widgets()],
            "active_pane": 1 if self.tabs is self.secondary_tabs else 0,
            "expanded_dirs": sorted(self.expanded_project_dirs),
            "split": not self.secondary_tabs.isHidden(),
            "split_sizes": self.editor_pane_splitter.sizes(),
        }

    def clear_tab_widget(self, pane):
        while pane.count():
            widget = pane.widget(0)
            pane.removeTab(0)
            widget.deleteLater()

    def restore_project_tab_state(self, project_dir):
        state = self.project_tab_states.get(self.project_state_key(project_dir), {})
        self.expanded_project_dirs = set(state.get("expanded_dirs", []))
        panes = state.get("panes", [])
        for pane_index, pane in enumerate(self.all_tab_widgets()):
            self.set_active_pane(pane)
            self.clear_tab_widget(pane)
            pane_state = panes[pane_index] if pane_index < len(panes) else {}
            for entry in pane_state.get("tabs", []):
                path = entry.get("file_path")
                if path and project_dir and not self.path_is_within(path, project_dir):
                    path = None
                if entry.get("kind") == "image" and path and os.path.isfile(path):
                    preview = ImagePreview(path, pane)
                    preview.file_path = path
                    preview.installEventFilter(self)
                    index = pane.addTab(preview, entry.get("title") or os.path.basename(path))
                    self.add_tab_close_button(index, preview, pane)
                    pane.setTabToolTip(index, os.path.abspath(path))
                else:
                    if path and not os.path.isfile(path):
                        path = None
                    content = entry.get("content")
                    draft_path = entry.get("draft_path")
                    if content is None and draft_path and os.path.isfile(draft_path):
                        try:
                            with open(draft_path, "r", encoding="utf-8", errors="replace") as draft:
                                content = draft.read()
                        except OSError:
                            content = None
                    if content is None and path:
                        try:
                            with open(path, "r", encoding="utf-8", errors="replace") as source:
                                content = source.read()
                        except OSError:
                            content = ""
                    editor = self.new_tab(file_path=path, content=content or "")
                    pane = self.pane_for_widget(editor)
                    index = pane.indexOf(editor)
                    if entry.get("dirty") and index >= 0:
                        pane.setTabText(index, f"{entry.get('title') or 'untitled.py'}*")
                    cursor = entry.get("cursor", [0, 0])
                    try:
                        editor.setCursorPosition(max(0, int(cursor[0])), max(0, int(cursor[1])))
                        editor.setFirstVisibleLine(max(0, int(entry.get("scroll_line", 0))))
                    except (TypeError, ValueError, IndexError):
                        pass
            if pane.count():
                current = int(pane_state.get("current", 0))
                pane.setCurrentIndex(max(0, min(current, pane.count() - 1)))
        self.toggle_editor_split(bool(state.get("split", False)))
        if state.get("split"):
            sizes = state.get("split_sizes")
            if isinstance(sizes, list) and len(sizes) == 2:
                self.editor_pane_splitter.setSizes(sizes)
        active_pane = int(state.get("active_pane", 0) or 0)
        self.set_active_pane(self.secondary_tabs if active_pane == 1 and not self.secondary_tabs.isHidden() else self.primary_tabs)
        QTimer.singleShot(0, self.restore_expanded_project_dirs)

    def restore_expanded_project_dirs(self):
        for path in sorted(self.expanded_project_dirs, key=lambda value: value.count(os.sep)):
            if self.path_is_within(path, self.repo_dir) and os.path.isdir(path):
                index = self.file_model.index(path)
                if index.isValid():
                    self.file_tree.expand(index)

    def restore_session_layout(self):
        self._restoring_session = True
        if self.workspace_state.get("split"):
            self.toggle_editor_split(True)
            sizes = self.workspace_state.get("split_sizes")
            if isinstance(sizes, list) and len(sizes) == 2:
                self.editor_pane_splitter.setSizes(sizes)
        self._restoring_session = False
        self.schedule_session_save()

    def on_project_tree_expanded(self, index):
        path = self.file_model.filePath(index)
        if path:
            self.expanded_project_dirs.add(os.path.abspath(path))
            self.schedule_session_save()

    def on_project_tree_collapsed(self, index):
        path = self.file_model.filePath(index)
        if path:
            self.expanded_project_dirs.discard(os.path.abspath(path))
            self.schedule_session_save()

    def schedule_session_save(self):
        if not getattr(self, "_restoring_session", False) and hasattr(self, "session_timer"):
            self.session_timer.start()

    def save_workspace_session(self):
        if getattr(self, "_restoring_session", False) or not hasattr(self, "primary_tabs"):
            return
        self.save_project_tab_state()
        try:
            os.makedirs(os.path.join(self.session_dir, "drafts"), exist_ok=True)
        except OSError as exc:
            self.status_label.setText(f"Could not create workspace recovery folder: {exc}")
            return
        for key, state in self.project_tab_states.items():
            for pane_index, pane_state in enumerate(state.get("panes", [])):
                for tab_index, entry in enumerate(pane_state.get("tabs", [])):
                    content = entry.get("content")
                    if entry.get("kind") != "code" or content is None or not (entry.get("dirty") or not entry.get("file_path")):
                        continue
                    identity = f"{key}|{pane_index}|{tab_index}|{entry.get('file_path') or entry.get('title')}"
                    draft_name = hashlib.sha256(identity.encode("utf-8", errors="replace")).hexdigest() + ".py"
                    draft_path = os.path.join(self.session_dir, "drafts", draft_name)
                    try:
                        with open(draft_path, "w", encoding="utf-8", newline="\n") as draft:
                            draft.write(content)
                        entry["draft_path"] = draft_path
                    except OSError as exc:
                        self.status_label.setText(f"Could not save recovery draft: {exc}")
        self.workspace_state = {
            "active_project": self.active_project_dir,
            "projects": self.project_tab_states,
            "split": not self.secondary_tabs.isHidden(),
            "split_sizes": self.editor_pane_splitter.sizes(),
        }
        temporary = self.workspace_file + ".tmp"
        try:
            with open(temporary, "w", encoding="utf-8", newline="\n") as session_file:
                json.dump(self.workspace_state, session_file, ensure_ascii=False, indent=2)
            os.replace(temporary, self.workspace_file)
        except OSError as exc:
            self.status_label.setText(f"Could not save workspace recovery: {exc}")

    def set_active_project(self, project_dir):
        project_dir = os.path.abspath(project_dir)
        changed = (
            self.active_project_dir is None
            or self.project_state_key(project_dir) != self.project_state_key(self.active_project_dir)
        )
        if changed:
            self.save_project_tab_state()
            for pane in self.all_tab_widgets():
                self.clear_tab_widget(pane)
        self.repo_dir = project_dir
        self.active_project_dir = project_dir
        self.file_model.setRootPath(self.repo_dir)
        self.file_tree.setRootIndex(self.file_model.index(self.repo_dir))
        if changed or (not self.primary_tabs.count() and not self.secondary_tabs.count()):
            self.restore_project_tab_state(project_dir)
        self.git_folder_label.setText(f"<b>Repo:</b> {os.path.basename(self.repo_dir)}")
        self.git_folder_label.setToolTip(self.repo_dir)
        self.git_remote_input.clear()
        self.refresh_projects_list()
        self.refresh_git_status()
        self.schedule_session_save()
        if not self._restoring_session:
            self.save_workspace_session()

    def import_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Import Files into Project", "", "All Files (*)")
        if not paths:
            return
        destination_dir = self.repo_dir
        os.makedirs(destination_dir, exist_ok=True)
        copied = 0
        for source in paths:
            target = os.path.join(destination_dir, os.path.basename(source))
            if os.path.normcase(os.path.abspath(source)) == os.path.normcase(os.path.abspath(target)):
                continue
            if os.path.exists(target):
                answer = QMessageBox.question(self, "Replace File?", f"{os.path.basename(target)} already exists. Replace it?")
                if answer != QMessageBox.StandardButton.Yes:
                    continue
            try:
                shutil.copy2(source, target)
                copied += 1
            except OSError as exc:
                QMessageBox.warning(self, "Import Files", f"Could not copy {source}:\n{exc}")
        self.status_label.setText(f"Imported {copied} file(s) into {destination_dir}")
        self.file_model.setRootPath(self.repo_dir)
        self.file_tree.setRootIndex(self.file_model.index(self.repo_dir))

    def show_file_context_menu(self, position):
        menu = QMenu(self.file_tree)
        create_action = QAction("+ New File in Project...", menu)
        create_action.triggered.connect(self.create_project_file)
        menu.addAction(create_action)
        menu.addSeparator()
        menu.addActions(self.file_actions_menu.actions())
        menu.exec(self.file_tree.viewport().mapToGlobal(position))
    def setup_menus_and_toolbar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        self.new_file_action = QAction("New File", self)
        self.new_file_action.setShortcut(QKeySequence("Ctrl+N"))
        self.new_file_action.triggered.connect(lambda: self.new_tab())
        self.open_file_action = QAction("Open...", self)
        self.open_file_action.setShortcut(QKeySequence("Ctrl+O"))
        self.open_file_action.triggered.connect(self.open_file)
        self.save_file_action = QAction("Save", self)
        self.save_file_action.setShortcut(QKeySequence("Ctrl+S"))
        self.save_file_action.triggered.connect(self.save_file)
        self.save_as_action = QAction("Save As...", self)
        self.save_as_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.save_as_action.triggered.connect(self.save_file_as)
        self.new_project_action = QAction("New Project...", self)
        self.new_project_action.triggered.connect(self.new_project)
        self.import_files_action = QAction("Import Files...", self)
        self.import_files_action.triggered.connect(self.import_files)
        file_actions = [self.new_file_action, self.open_file_action, self.save_file_action,
                        self.save_as_action, self.new_project_action, self.import_files_action]
        file_menu.addActions(file_actions)
        self.file_actions_menu = QMenu(self)
        self.file_actions_menu.addActions(file_actions)

        edit_menu = menubar.addMenu("&Edit")
        for label, shortcut, slot in (
            ("Find...", "Ctrl+F", self.show_find_dialog),
            ("Replace...", "Ctrl+H", self.show_find_dialog),
            ("Find Next", "F3", self.find_next),
        ):
            action = QAction(label, self)
            action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(lambda _checked=False, handler=slot: handler())
            edit_menu.addAction(action)

        tools_menu = menubar.addMenu("&Tools")
        build_action = QAction("Build EXE..." if os.name == "nt" else "Build Executable...", self)
        build_action.triggered.connect(lambda _checked=False: self.build_executable())
        tools_menu.addAction(build_action)

        view_menu = menubar.addMenu("&View")
        theme_menu = view_menu.addMenu("Theme")
        self.theme_actions = {}
        for name in THEMES:
            action = QAction(name, self, checkable=True)
            action.setChecked(name == self.current_theme_name)
            action.triggered.connect(lambda checked, theme=name: self.on_theme_changed(theme))
            theme_menu.addAction(action)
            self.theme_actions[name] = action
        view_menu.addSeparator()
        self.sidebar_toggle_action = QAction("Show Sidebar", self, checkable=True)
        self.sidebar_toggle_action.setChecked(False)
        self.sidebar_toggle_action.triggered.connect(self.toggle_sidebar)
        view_menu.addAction(self.sidebar_toggle_action)
        self.output_toggle_action = QAction("Show Output", self, checkable=True)
        self.output_toggle_action.setChecked(False)
        self.output_toggle_action.triggered.connect(self.toggle_output)
        view_menu.addAction(self.output_toggle_action)
        self.split_toggle_action = QAction("Split Editor Right", self, checkable=True)
        self.split_toggle_action.setChecked(False)
        self.split_toggle_action.triggered.connect(self.toggle_editor_split)
        view_menu.addSeparator()
        view_menu.addAction(self.split_toggle_action)

        help_menu = menubar.addMenu("&Help")
        self.check_updates_action = QAction("Check for Updates...", self)
        self.check_updates_action.triggered.connect(self.check_for_updates)
        help_menu.addAction(self.check_updates_action)
        help_menu.addSeparator()
        self.about_action = QAction("About PyForge", self)
        self.about_action.triggered.connect(self.show_about_dialog)
        help_menu.addAction(self.about_action)
        self.feedback_action = QAction("Feedback...", self)
        self.feedback_action.triggered.connect(self.open_feedback_dialog)
        help_menu.addAction(self.feedback_action)

        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setContentsMargins(3, 2, 3, 2)
        toolbar.setStyleSheet("QToolBar { spacing: 4px; }")
        self.addToolBar(toolbar)
        self.run_btn = QPushButton("Run")
        self.run_btn.setToolTip("Run current file (Ctrl+Enter)")
        self.run_btn.setStyleSheet("background-color: #2ea043; color: white; font-weight: bold; padding: 4px 10px;")
        self.run_btn.setShortcut(QKeySequence("Ctrl+Return"))
        self.run_btn.clicked.connect(self.run_current_script)
        toolbar.addWidget(self.run_btn)
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setToolTip("Stop the running script or build (Shift+F5)")
        self.stop_btn.setShortcut(QKeySequence("Shift+F5"))
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_processes)
        toolbar.addWidget(self.stop_btn)
        external_btn = QPushButton("Run in Terminal")
        external_btn.setToolTip("Run in an external terminal window, for arrow keys and key combos (Ctrl+Shift+Enter)")
        external_btn.setShortcut(QKeySequence("Ctrl+Shift+Return"))
        external_btn.clicked.connect(lambda _checked=False: self.run_in_external_terminal())
        toolbar.addWidget(external_btn)
        toolbar.addSeparator()
        toolbar.addWidget(QLabel("Python:"))
        self.python_selector = QComboBox()
        self.python_selector.setMinimumWidth(145)
        self.python_selector.setMaximumWidth(230)
        self.python_selector.currentIndexChanged.connect(self.on_python_changed)
        toolbar.addWidget(self.python_selector)
        add_py_btn = QPushButton("Add")
        add_py_btn.setToolTip("Add a Python interpreter")
        add_py_btn.clicked.connect(self.browse_python_interpreter)
        toolbar.addWidget(add_py_btn)
        self.status_label = QLabel("Ready")
        self.statusBar().addPermanentWidget(self.status_label, 1)

    def open_feedback_dialog(self):
        dialog = FeedbackDialog(self, self)
        dialog.exec()

    def show_about_dialog(self):
        interpreter = self.python_selector.currentText().strip() or self.current_python()
        QMessageBox.information(
            self,
            "About PyForge",
            f"PyForge — Version {APP_VERSION}\nActive Python interpreter: {interpreter}",
        )

    def check_for_updates(self, silent=False):
        if self.update_check_worker and self.update_check_worker.isRunning():
            return
        self._silent_update_check = bool(silent)
        if not self._silent_update_check:
            self.status_label.setText("Checking for PyForge updates...")
        self.check_updates_action.setEnabled(False)
        self.update_check_worker = UpdateCheckWorker(self)
        self.update_check_worker.completed.connect(self.on_update_check_finished)
        self.update_check_worker.start()

    @staticmethod
    def parse_version_tuple(version):
        text = str(version or "").strip().lstrip("vV").split("-", 1)[0]
        try:
            return tuple(int(piece) for piece in text.split("."))
        except ValueError:
            return ()

    def on_update_check_finished(self, release, error):
        silent = getattr(self, "_silent_update_check", False)
        self._silent_update_check = False
        self.check_updates_action.setEnabled(True)
        if error:
            if not silent:
                self.status_label.setText("Update check failed")
                QMessageBox.warning(self, "Check for Updates", f"Could not check GitHub Releases:\n{error}")
            return
        self.latest_release = release
        latest = release.get("tag_name") or release.get("name") or "a new release"
        latest_tuple = self.parse_version_tuple(latest)
        current_tuple = self.parse_version_tuple(APP_VERSION)
        if latest_tuple and current_tuple and latest_tuple <= current_tuple:
            if not silent:
                self.status_label.setText("PyForge is up to date")
                QMessageBox.information(self, "Check for Updates", f"PyForge is up to date (v{APP_VERSION}).")
            return

        if not latest_tuple or not current_tuple:
            if not silent:
                self.status_label.setText("Could not determine the latest PyForge version")
                QMessageBox.warning(self, "Check for Updates", "GitHub returned a release with an invalid version.")
            return

        box = QMessageBox(self)
        box.setWindowTitle("PyForge Update Available")
        box.setText(f"PyForge {latest} is available. You are running v{APP_VERSION}.")
        install_button = box.addButton("Install Update", QMessageBox.ButtonRole.AcceptRole)
        release_button = box.addButton("View Release", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        if box.clickedButton() is install_button:
            self.install_update_release(release)
        elif box.clickedButton() is release_button:
            QDesktopServices.openUrl(QUrl(release.get("html_url", "")))

    def install_update_release(self, release):
        release_url = release.get("html_url", "")
        if not getattr(sys, "frozen", False):
            if release_url:
                QDesktopServices.openUrl(QUrl(release_url))
            else:
                QMessageBox.warning(self, "Install Update", "This GitHub release does not include a release page URL.")
            return

        assets = release.get("assets", [])
        exe_asset = next(
            (asset for asset in assets if str(asset.get("name", "")).lower() == "pyforge.exe"),
            None,
        )
        if exe_asset is None:
            exe_asset = next(
                (asset for asset in assets if str(asset.get("name", "")).lower().endswith(".exe")),
                None,
            )
        download_url = exe_asset.get("browser_download_url") if exe_asset else None
        if not download_url:
            QMessageBox.warning(self, "Install Update", "This release has no downloadable PyForge.exe asset.")
            return
        if self.update_download_worker and self.update_download_worker.isRunning():
            return

        self.update_progress_dialog = QProgressDialog("Downloading PyForge update...", "Cancel", 0, 100, self)
        self.update_progress_dialog.setWindowTitle("PyForge Update")
        self.update_progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.update_progress_dialog.setAutoClose(False)
        self.update_progress_dialog.setAutoReset(False)
        self.update_progress_dialog.setValue(0)
        self.update_download_worker = UpdateDownloadWorker(download_url, self)
        self.update_download_worker.progress.connect(self.on_update_download_progress)
        self.update_download_worker.completed.connect(self.on_update_download_finished)
        self.update_progress_dialog.canceled.connect(self.update_download_worker.requestInterruption)
        self.update_progress_dialog.show()
        self.update_download_worker.start()

    def on_update_download_progress(self, percent):
        if not self.update_progress_dialog:
            return
        if percent < 0:
            self.update_progress_dialog.setRange(0, 0)
        else:
            if self.update_progress_dialog.maximum() == 0:
                self.update_progress_dialog.setRange(0, 100)
            self.update_progress_dialog.setValue(max(0, min(100, percent)))

    def on_update_download_finished(self, success, download_path, message):
        if self.update_download_worker and self.update_download_worker.isRunning():
            self.update_download_worker.wait()
        if self.update_progress_dialog:
            self.update_progress_dialog.close()
            self.update_progress_dialog = None
        if not success:
            QMessageBox.warning(self, "PyForge Update", f"Update download failed:\n{message}")
            return
        if not os.path.isfile(download_path) or os.path.getsize(download_path) <= 1_000_000:
            QMessageBox.warning(self, "PyForge Update", "The downloaded update is missing or too small to install.")
            return

        executable_path = os.path.abspath(sys.executable)
        executable_name = os.path.basename(executable_path)
        old_pid = os.getpid()
        batch_path = os.path.join(tempfile.gettempdir(), "pyforge_updater.bat")
        batch_script = "\r\n".join((
            "@echo off",
            "setlocal",
            'set "_MEIPASS2="',
            'set "_PYI_ARCHIVE_FILE="',
            f'set "TARGET={executable_path}"',
            f'set "UPDATE={os.path.abspath(download_path)}"',
            f'set "IMAGE={executable_name}"',
            f'set "OLD_PID={old_pid}"',
            "for /L %%N in (1,1,20) do (",
            '  tasklist /FI "PID eq %OLD_PID%" /FI "IMAGENAME eq %IMAGE%" /NH | find /I "%IMAGE%" >nul',
            "  if errorlevel 1 goto replace",
            "  timeout /t 1 /nobreak >nul",
            ")",
            ":replace",
            "for /L %%N in (1,1,5) do (",
            '  move /Y "%UPDATE%" "%TARGET%" >nul',
            "  if not errorlevel 1 goto launch",
            "  if %%N lss 5 timeout /t 1 /nobreak >nul",
            ")",
            "exit /b 1",
            ":launch",
            'start "" "%TARGET%"',
            'del "%~f0"',
            "",
        ))
        try:
            with open(batch_path, "w", encoding="utf-8", newline="") as batch_file:
                batch_file.write(batch_script)
            updater_env = os.environ.copy()
            updater_env.pop("_MEIPASS2", None)
            updater_env.pop("_PYI_ARCHIVE_FILE", None)
            subprocess.Popen(
                ["cmd.exe", "/c", batch_path],
                cwd=tempfile.gettempdir(),
                env=updater_env,
                creationflags=NO_WINDOW,
                close_fds=True,
            )
        except OSError as exc:
            QMessageBox.critical(self, "PyForge Update", f"Could not start the updater helper:\n{exc}")
            return
        app = QApplication.instance()
        if app:
            app.quit()

    # --- Theme Switcher ---
    def on_theme_changed(self, theme_name):
        self.current_theme_name = theme_name
        self.settings.setValue("theme", self.current_theme_name)
        self.settings.sync()
        for name, action in getattr(self, "theme_actions", {}).items():
            action.setChecked(name == theme_name)
        self.apply_ui_theme(theme_name)
        for pane in self.all_tab_widgets():
            for i in range(pane.count()):
                editor = pane.widget(i)
                if isinstance(editor, CodeEditorTab):
                    editor.apply_theme(theme_name)
        self.schedule_session_save()

    def apply_ui_theme(self, theme_name):
        t = THEMES.get(theme_name, THEMES["GitHub Dark"])
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{ background-color: {t['ui_bg']}; color: {t['fg']}; font-family: Segoe UI, sans-serif; }}
            QPushButton {{ background-color: {t['btn_bg']}; border: 1px solid {t['border']}; padding: 5px 9px; border-radius: 4px; color: {t['fg']}; }}
            QPushButton:hover {{ background-color: {t['btn_hover']}; }}
            QPushButton:disabled {{ color: {t['margin_fg']}; background-color: {t['panel_bg']}; }}
            QLineEdit, QComboBox, QSpinBox {{ background-color: {t['panel_bg']}; border: 1px solid {t['border']}; padding: 5px; border-radius: 4px; color: {t['fg']}; selection-background-color: {t['btn_hover']}; }}
            QDialog {{ background-color: {t['ui_bg']}; color: {t['fg']}; }}
            QScrollArea {{ background-color: {t['panel_bg']}; border: 0; }}
            #activityBar {{ background-color: {t['ui_bg']}; border-right: 1px solid {t['border']}; }}
            #activityBar QPushButton {{ background-color: transparent; border: 1px solid transparent; color: {t['fg']}; padding: 2px; border-radius: 5px; text-align: center; }}
            #activityBar QPushButton:hover {{ background-color: {t['btn_hover']}; border: 1px solid {t['margin_fg']}; }}
            #activityBar QPushButton:checked {{ background-color: {t['btn_hover']}; border: 1px solid {t['border']}; }}
            QPlainTextEdit, QListWidget, QTreeView {{ background-color: {t['panel_bg']}; border: 1px solid {t['border']}; color: {t['fg']}; selection-background-color: {t['btn_hover']}; selection-color: {t['fg']}; outline: 0; }}
            QTreeView::item {{ padding: 3px; }}
            QTreeView::item:hover {{ background-color: {t['btn_hover']}; }}
            QTreeView::item:selected {{ background-color: {t['btn_hover']}; color: {t['fg']}; }}
            QHeaderView::section {{ background-color: {t['panel_bg']}; color: {t['fg']}; border: 1px solid {t['border']}; padding: 4px; }}
            QTabWidget::pane {{ border: 1px solid {t['border']}; }}
            QTabBar::tab {{ background: {t['panel_bg']}; padding: 7px 12px; border: 1px solid {t['border']}; color: {t['fg']}; }}
            QTabBar::tab:selected {{ background: {t['ui_bg']}; border-bottom-color: {t['ui_bg']}; font-weight: bold; }}
            QTabBar QToolButton {{ color: {t['fg']}; background-color: transparent; border: 0; padding: 0; margin: 2px; font-size: 12px; }}
            QTabBar QToolButton:hover {{ color: {t['fg']}; background-color: {t['btn_hover']}; border-radius: 3px; }}
            QMenuBar {{ background-color: {t['ui_bg']}; color: {t['fg']}; border-bottom: 1px solid {t['border']}; }}
            QMenuBar::item {{ background: transparent; padding: 5px 9px; }}
            QMenuBar::item:selected {{ background-color: {t['btn_hover']}; }}
            QMenu {{ background-color: {t['panel_bg']}; color: {t['fg']}; border: 1px solid {t['border']}; padding: 4px; }}
            QMenu::item {{ padding: 5px 22px 5px 18px; }}
            QMenu::item:selected {{ background-color: {t['btn_hover']}; }}
            QToolBar {{ background-color: {t['ui_bg']}; border: 0; border-bottom: 1px solid {t['border']}; padding: 2px; }}
            QStatusBar {{ background-color: {t['ui_bg']}; color: {t['fg']}; border-top: 1px solid {t['border']}; }}
            QScrollBar:vertical {{ background: {t['ui_bg']}; width: 12px; margin: 0; border: 0; }}
            QScrollBar::handle:vertical {{ background: {t['border']}; min-height: 24px; border-radius: 5px; margin: 2px; }}
            QScrollBar::handle:vertical:hover {{ background: {t['margin_fg']}; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; border: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
            QScrollBar:horizontal {{ background: {t['ui_bg']}; height: 12px; margin: 0; border: 0; }}
            QScrollBar::handle:horizontal {{ background: {t['border']}; min-width: 24px; border-radius: 5px; margin: 2px; }}
            QScrollBar::handle:horizontal:hover {{ background: {t['margin_fg']}; }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; border: 0; }}
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}
        """)
        self.run_btn.setStyleSheet("background-color: #2ea043; color: white; font-weight: bold; padding: 4px 10px;")
        if hasattr(self, "activity_icon_buttons"):
            self.refresh_activity_icons(theme_name)
    # --- Git & GitHub Integration ---
    def choose_git_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Git Repository Folder", self.repo_dir)
        if folder:
            self.set_active_project(folder)

    def run_git_cmd(self, args, working_dir=None):
        if not shutil.which("git"):
            self.git_log.appendPlainText("Error: 'git' is not installed or not in system PATH.")
            return
        if self.git_process.state() == QProcess.ProcessState.Running:
            self.git_log.appendPlainText("A Git command is already running.")
            return
        self.last_git_command = list(args)
        self.git_log.appendPlainText(f"> git {' '.join(args)}")
        self.git_process.setWorkingDirectory(working_dir or self.repo_dir)
        self.git_process.start("git", args)

    def on_git_command_finished(self, exit_code, _exit_status):
        if getattr(self, "last_git_command", [None])[0] == "clone" and self.pending_clone_dir:
            target_dir = self.pending_clone_dir
            self.pending_clone_dir = None
            if exit_code == 0 and os.path.isdir(target_dir):
                self.set_active_project(target_dir)
                self.show_drawer_page(self.git_page_index, "Git / GitHub")
            else:
                self.git_log.appendPlainText("Git clone failed; the active project was not changed.")
                self.refresh_git_status()
            return
        if self.git_pending_commit is not None and getattr(self, "last_git_command", None) == ["add", "."]:
            message = self.git_pending_commit
            self.git_pending_commit = None
            if exit_code == 0:
                self.run_git_cmd(["commit", "-m", message])
            else:
                self.git_log.appendPlainText("Git staging failed; commit was not run.")
                self.refresh_git_status()
            return
        self.refresh_git_status()

    def set_git_remote(self):
        url = self.git_remote_input.text().strip()
        if not url:
            return
        self.pending_remote_url = url
        self.remote_worker = SubprocessWorker(["git", "remote"], cwd=self.repo_dir, parent=self)
        self.remote_worker.completed.connect(self.on_remote_list_loaded)
        self.remote_worker.start()

    def on_remote_list_loaded(self, result):
        stdout, _stderr, return_code, error = result
        if error or return_code != 0:
            self.git_log.appendPlainText(f"Could not inspect Git remotes: {error or 'git remote failed'}")
            return
        if "origin" in stdout.splitlines():
            self.run_git_cmd(["remote", "set-url", "origin", self.pending_remote_url])
        else:
            self.run_git_cmd(["remote", "add", "origin", self.pending_remote_url])
        self.pending_remote_url = None
    def clone_github_repo(self):
        url = self.git_remote_input.text().strip()
        if not url:
            self.git_log.appendPlainText("Enter a GitHub repository URL first.")
            return
        parent_dir = QFileDialog.getExistingDirectory(self, "Select Destination Folder for Clone")
        if parent_dir:
            repo_name = url.rstrip("/").split("/")[-1].replace(".git", "")
            target_dir = os.path.join(parent_dir, repo_name)
            if os.path.exists(target_dir):
                QMessageBox.warning(self, "Clone Repository", f"The destination already exists:\n{target_dir}")
                return
            if not shutil.which("git"):
                self.git_log.appendPlainText("Error: 'git' is not installed or not in system PATH.")
                return
            if self.git_process.state() == QProcess.ProcessState.Running:
                self.git_log.appendPlainText("A Git command is already running.")
                return
            self.pending_clone_dir = target_dir
            self.run_git_cmd(["clone", url], working_dir=parent_dir)

    def git_commit(self):
        msg = self.git_commit_input.text().strip()
        if not msg:
            self.git_log.appendPlainText("Please enter a commit message.")
            return
        if self.git_process.state() == QProcess.ProcessState.Running:
            self.git_log.appendPlainText("A Git command is already running.")
            return
        self.git_commit_input.clear()
        self.git_pending_commit = msg
        self.run_git_cmd(["add", "."])

    def refresh_git_status(self):
        self.git_status_list.clear()
        if not shutil.which("git"):
            self.git_branch_label.setText("Branch: Git not found in PATH")
            return
        if self.git_status_worker and self.git_status_worker.isRunning():
            return
        self.git_branch_label.setText("Branch: checking...")
        self.git_status_worker = GitStatusWorker(self.repo_dir, self)
        self.git_status_worker.completed.connect(self.on_git_status_loaded)
        self.git_status_worker.start()

    def on_git_status_loaded(self, result):
        stdout, stderr, return_code, remote, error = result
        self.git_status_list.clear()
        if error:
            self.git_branch_label.setText(f"Git error: {error}")
            return
        if return_code != 0:
            self.git_branch_label.setText("Branch: Not a Git repository (click 'git init')")
            return
        lines = [line for line in stdout.splitlines() if line.strip()]
        branch_line = lines.pop(0) if lines and lines[0].startswith("## ") else ""
        branch = branch_line[3:].split("...", 1)[0] if branch_line else "(unknown)"
        self.git_branch_label.setText(f"<b>Branch:</b> {branch}")
        if remote and not self.git_remote_input.text():
            self.git_remote_input.setText(remote)
        if lines:
            for line in lines:
                self.git_status_list.addItem(line)
        else:
            self.git_status_list.addItem("Working tree clean")
    # --- Python Version Chooser ---
    def populate_interpreters(self):
        self.python_selector.blockSignals(True)
        self.python_selector.clear()
        for label, path in discover_python_interpreters():
            self.python_selector.addItem(label, path)
        self.python_selector.blockSignals(False)
        self.on_python_changed()

    def browse_python_interpreter(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Python Executable")
        if file_path:
            self.python_selector.addItem(f"Custom ({file_path})", file_path)
            self.python_selector.setCurrentIndex(self.python_selector.count() - 1)

    def current_python(self):
        # In the packaged app sys.executable is PyForge itself, never a Python.
        fallback = "" if getattr(sys, "frozen", False) else sys.executable
        return self.python_selector.currentData() or fallback

    def missing_requirements(self):
        """List what is missing: Python itself, or the packages PyForge uses."""
        python = self.current_python()
        if not python:
            return ["Python", "Ruff", "PyInstaller"]
        check = ("import importlib.util as u; "
                 "print(*[n for n in ('ruff', 'PyInstaller') if u.find_spec(n) is None])")
        try:
            result = subprocess.run([python, "-c", check], capture_output=True, text=True,
                                    timeout=15, creationflags=NO_WINDOW)
        except (OSError, subprocess.TimeoutExpired):
            return []
        names = {"ruff": "Ruff", "PyInstaller": "PyInstaller"}
        return [names[n] for n in result.stdout.split() if n in names]

    def offer_setup(self):
        if os.name != "nt":
            return
        missing = self.missing_requirements()
        if not missing:
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("PyForge Setup")
        box.setText("Missing: " + ", ".join(missing))
        box.setInformativeText("Run the setup script to install what's missing? This needs an internet connection.")
        box.setDetailedText(SETUP_BAT)
        run_button = box.addButton("Run Setup", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Not Now", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is run_button:
            self.run_setup_script()

    def run_setup_script(self):
        folder = os.path.dirname(RUNTIME_DIR)
        env = os.environ.copy()
        env["PYFORGE_RUNTIME"] = RUNTIME_DIR
        env.pop("PYFORGE_PYTHON", None)
        if self.current_python():
            env["PYFORGE_PYTHON"] = self.current_python()
        try:
            with open(os.path.join(folder, "pyforge_setup.bat"), "w", encoding="ascii", newline="\r\n") as f:
                f.write(SETUP_BAT)
            process = subprocess.Popen(["cmd.exe", "/c", "pyforge_setup.bat"], cwd=folder, env=env,
                                       creationflags=subprocess.CREATE_NEW_CONSOLE)
        except OSError as exc:
            QMessageBox.warning(self, "PyForge Setup", f"Could not run setup:\n{exc}")
            return
        timer = QTimer(self)

        def check_finished():
            if process.poll() is None:
                return
            timer.stop()
            if process.returncode == 0:
                had_python = env.get("PYFORGE_PYTHON")
                if not had_python:
                    self.populate_interpreters()
                self.status_label.setText("  Setup finished")
            else:
                self.status_label.setText("  Setup did not finish")

        timer.timeout.connect(check_finished)
        timer.start(1000)

    def require_python(self):
        if self.current_python():
            return True
        if os.name == "nt":
            self.offer_setup()
        else:
            QMessageBox.warning(self, "Python Not Found", "Use the Add button to choose a Python interpreter.")
        return False

    def on_python_changed(self):
        py_path = self.current_python()
        self.term_output.appendPlainText("")
        self.term_output.appendPlainText(f"[Environment switched to: {py_path}]")
        self.refresh_installed_packages()

    # --- Multi-Tab File Management ---
    @property
    def tabs(self):
        return getattr(self, "active_tab_widget", getattr(self, "primary_tabs", None))

    def all_tab_widgets(self):
        return [pane for pane in (getattr(self, "primary_tabs", None), getattr(self, "secondary_tabs", None)) if pane is not None]

    def pane_for_widget(self, widget):
        for pane in self.all_tab_widgets():
            if pane.indexOf(widget) >= 0:
                return pane
        return self.tabs

    def set_active_pane(self, pane):
        if pane not in self.all_tab_widgets():
            return
        self.active_tab_widget = pane
        self.update_save_activity_button()

    def eventFilter(self, watched, event):
        console = getattr(self, "run_console", None)
        if console is not None and watched is console.viewport():
            if (event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton
                    and not console.textCursor().hasSelection()):
                block = console.cursorForPosition(event.position().toPoint()).block()
                self.open_traceback_line(block.text())
            return False
        if event.type() == QEvent.Type.FocusIn:
            if watched in self.all_tab_widgets():
                self.set_active_pane(watched)
            else:
                pane = self.pane_for_widget(watched)
                if pane in self.all_tab_widgets():
                    self.set_active_pane(pane)
        return super().eventFilter(watched, event)

    def update_split_buttons(self):
        split_open = not self.secondary_tabs.isHidden()
        for button in self.split_buttons:
            button.setChecked(split_open)
            button.setToolTip("Split screen")

    def build_split_menu(self):
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        menu.addSection("Open on the right")
        count = self.primary_tabs.count()
        if count < 2:
            menu.addAction("Open another file first").setEnabled(False)
        else:
            for index in range(count):
                widget = self.primary_tabs.widget(index)
                title = self.primary_tabs.tabText(index).replace("&", "&&")
                if widget is self.primary_tabs.currentWidget():
                    title += "  (current)"
                action = menu.addAction(title)
                action.setToolTip(self.primary_tabs.tabToolTip(index))
                action.triggered.connect(
                    lambda _checked=False, chosen=widget:
                    self.move_tab_to_split(chosen, self.primary_tabs.currentWidget()))
        if not self.secondary_tabs.isHidden():
            menu.addSeparator()
            close = menu.addAction("Close split screen")
            close.triggered.connect(lambda _checked=False: self.toggle_editor_split(False))
        return menu

    def show_split_menu(self, button):
        # Clicking a checkable button flips it, so put it back to match the split.
        self.update_split_buttons()
        menu = self.build_split_menu()
        # Drop down from the button, with right edges lined up.
        corner = button.mapToGlobal(button.rect().bottomRight())
        corner.setX(corner.x() - menu.sizeHint().width())
        menu.exec(corner)
        menu.deleteLater()

    def move_tab_to_split(self, widget, anchor):
        index = self.primary_tabs.indexOf(widget)
        if index < 0 or self.primary_tabs.count() < 2:
            return
        if anchor is widget or self.primary_tabs.indexOf(anchor) < 0:
            anchor = self.primary_tabs.widget(index - 1 if index > 0 else 1)
        title = self.primary_tabs.tabText(index)
        tooltip = self.primary_tabs.tabToolTip(index)
        self.primary_tabs.removeTab(index)
        self.primary_tabs.setCurrentWidget(anchor)
        self.toggle_editor_split(True)
        new_index = self.secondary_tabs.addTab(widget, title)
        self.secondary_tabs.setTabToolTip(new_index, tooltip)
        self.add_tab_close_button(new_index, widget, self.secondary_tabs)
        self.secondary_tabs.setCurrentIndex(new_index)
        self.set_active_pane(self.secondary_tabs)
        widget.setFocus()
        self.schedule_session_save()

    def toggle_editor_split(self, visible=None):
        visible = self.secondary_tabs.isHidden() if visible is None else bool(visible)
        if not visible:
            while self.secondary_tabs.count():
                widget = self.secondary_tabs.widget(0)
                title = self.secondary_tabs.tabText(0)
                tooltip = self.secondary_tabs.tabToolTip(0)
                self.secondary_tabs.removeTab(0)
                index = self.primary_tabs.addTab(widget, title)
                self.primary_tabs.setTabToolTip(index, tooltip)
                self.add_tab_close_button(index, widget, self.primary_tabs)
        self.secondary_tabs.setVisible(visible)
        self.split_toggle_action.blockSignals(True)
        self.split_toggle_action.setChecked(visible)
        self.split_toggle_action.setText("Close Split" if visible else "Split Editor Right")
        self.split_toggle_action.blockSignals(False)
        self.update_split_buttons()
        if visible:
            if self.secondary_tabs.count() == 0 and self.primary_tabs.currentWidget() is not None:
                self.secondary_tabs.setCurrentIndex(-1)
            self.editor_pane_splitter.setSizes([max(1, self.width() // 2), max(1, self.width() // 2)])
            self.set_active_pane(self.secondary_tabs if self.secondary_tabs.hasFocus() else self.primary_tabs)
        else:
            self.set_active_pane(self.primary_tabs)
        self.schedule_session_save()

    def current_editor(self):
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, CodeEditorTab) else None

    def add_tab_close_button(self, index, tab_widget, pane=None):
        pane = pane or self.tabs
        close_button = QToolButton(pane)
        close_button.setText("✕")
        close_button.setToolTip("Close tab")
        close_button.setFixedSize(18, 18)
        close_button.clicked.connect(
            lambda _checked=False, widget=tab_widget, tab_container=pane: self.close_tab(tab_container.indexOf(widget), tab_container)
            if pane.indexOf(tab_widget) >= 0 else None
        )
        pane.tabBar().setTabButton(index, pane.tabBar().ButtonPosition.RightSide, close_button)
    def new_tab(self, file_path=None, content=""):
        pane = self.tabs
        if file_path:
            normalized_path = os.path.normcase(os.path.abspath(file_path))
            for existing_pane in self.all_tab_widgets():
                for index in range(existing_pane.count()):
                    existing = getattr(existing_pane.widget(index), "file_path", None)
                    if existing and os.path.normcase(os.path.abspath(existing)) == normalized_path:
                        existing_pane.setCurrentIndex(index)
                        self.set_active_pane(existing_pane)
                        return existing_pane.widget(index)
        editor = CodeEditorTab(file_path=file_path, theme_name=self.current_theme_name, font_size=self.editor_font_size,
                               tab_width=self.editor_tab_width, font_family=self.editor_font_family)
        editor.installEventFilter(self)
        editor.cursorPositionChanged.connect(lambda *_args: self.schedule_session_save())
        editor.SCN_UPDATEUI.connect(lambda *_args: self.schedule_session_save())
        if isinstance(content, (list, tuple)):
            content = "\n".join(content)
        normalized = str(content).replace("\r\n", "\n").replace("\r", "\n")
        editor.setText(normalized)
        editor.textChanged.connect(self.on_editor_text_changed)
        title = os.path.basename(file_path) if file_path else "untitled.py"
        idx = pane.addTab(editor, title)
        self.add_tab_close_button(idx, editor, pane)
        pane.setTabToolTip(idx, os.path.abspath(file_path) if file_path else "Unsaved file")
        pane.setCurrentIndex(idx)
        self.set_active_pane(pane)
        self.schedule_session_save()
        return editor

    def tab_is_dirty(self, index, pane=None):
        pane = pane or self.tabs
        return 0 <= index < pane.count() and pane.tabText(index).endswith("*")

    def ask_save_tab(self, index, pane=None):
        pane = pane or self.tabs
        editor = pane.widget(index)
        name = os.path.basename(editor.file_path) if getattr(editor, "file_path", None) else pane.tabText(index).rstrip("*")
        answer = QMessageBox.question(
            self, "Unsaved Changes", f"Save changes to {name}?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save
        )
        if answer == QMessageBox.StandardButton.Cancel:
            return False
        if answer == QMessageBox.StandardButton.Save:
            self.set_active_pane(pane)
            pane.setCurrentIndex(index)
            return self.save_file()
        return True

    def close_tab(self, index, pane=None):
        pane = pane or self.tabs
        if self.tab_is_dirty(index, pane) and not self.ask_save_tab(index, pane):
            return
        if pane.count() > 1:
            widget = pane.widget(index)
            pane.removeTab(index)
            widget.deleteLater()
        else:
            editor = pane.widget(index)
            if isinstance(editor, CodeEditorTab):
                editor.clear()
                editor.file_path = None
                pane.setTabText(index, "untitled.py")
                pane.setTabToolTip(index, "Unsaved file")
            else:
                pane.removeTab(index)
                editor.deleteLater()
                self.set_active_pane(pane)
                self.new_tab()
        self.update_save_activity_button()
        self.schedule_session_save()
    def on_tab_changed(self, index, pane=None):
        pane = pane or self.tabs
        self.set_active_pane(pane)
        self.update_save_activity_button()
        editor = pane.widget(index) if 0 <= index < pane.count() else None
        if getattr(editor, "file_path", None):
            self.highlight_active_file(editor)
        if isinstance(editor, CodeEditorTab) and self.auto_lint_enabled:
            self.run_ruff_lint()
        self.schedule_session_save()

    def highlight_active_file(self, editor=None):
        editor = editor or self.current_editor()
        path = getattr(editor, "file_path", None)
        if not path or not self.active_project_dir or not self.path_is_within(path, self.active_project_dir):
            return
        index = self.file_model.index(os.path.abspath(path))
        if not index.isValid():
            return
        parents = []
        parent = index.parent()
        while parent.isValid():
            parents.append(parent)
            parent = parent.parent()
        for parent in reversed(parents):
            self.file_tree.expand(parent)
        self.file_tree.setCurrentIndex(index)
        self.file_tree.scrollTo(index, QTreeView.ScrollHint.PositionAtCenter)

    def open_file_path(self, path):
        if not path:
            return
        path = os.path.abspath(path)
        containing_dir = os.path.dirname(path)
        if self.active_project_dir and not self.path_is_within(path, self.active_project_dir):
            answer = QMessageBox.question(
                self, "Switch Project?",
                f"This file is outside the active project. Switch the active project to:\n{containing_dir}?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.set_active_project(containing_dir)
        elif not self.active_project_dir:
            self.set_active_project(containing_dir)
        pane = self.tabs
        normalized = os.path.normcase(os.path.abspath(path))
        for index in range(pane.count()):
            widget = pane.widget(index)
            existing = getattr(widget, "file_path", None)
            if existing and os.path.normcase(os.path.abspath(existing)) == normalized:
                pane.setCurrentIndex(index)
                self.set_active_pane(pane)
                return
        image_extensions = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tif", ".tiff"}
        if os.path.splitext(path)[1].lower() in image_extensions:
            self.open_image_preview(path)
            return
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                self.new_tab(file_path=path, content=f.read())
        except OSError as exc:
            QMessageBox.critical(self, "Open File", f"Could not open file:\n{exc}")

    def open_image_preview(self, path):
        pane = self.tabs
        normalized = os.path.normcase(os.path.abspath(path))
        for existing_pane in self.all_tab_widgets():
            for index in range(existing_pane.count()):
                widget = existing_pane.widget(index)
                existing = getattr(widget, "file_path", None)
                if existing and os.path.normcase(os.path.abspath(existing)) == normalized:
                    existing_pane.setCurrentIndex(index)
                    self.set_active_pane(existing_pane)
                    return
        preview = ImagePreview(path, pane)
        preview.installEventFilter(self)
        preview.file_path = path
        index = pane.addTab(preview, os.path.basename(path))
        self.add_tab_close_button(index, preview, pane)
        pane.setTabToolTip(index, os.path.abspath(path))
        pane.setCurrentIndex(index)
        self.set_active_pane(pane)
        self.update_save_activity_button()
        self.schedule_session_save()
    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Python File", "", "Python Files (*.py);;All Files (*)"
        )
        if path:
            self.open_file_path(path)

    def save_file(self):
        editor = self.current_editor()
        if not editor:
            return False
        if not editor.file_path:
            return self.save_untitled_file(editor)
        try:
            with open(editor.file_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(editor.get_clean_code())
        except OSError as exc:
            QMessageBox.critical(self, "Save File", f"Could not save file:\n{exc}")
            return False
        index = self.tabs.currentIndex()
        self.tabs.setTabText(index, os.path.basename(editor.file_path))
        self.tabs.setTabToolTip(index, os.path.abspath(editor.file_path))
        self.update_save_activity_button()
        self.status_label.setText(f"Saved {os.path.basename(editor.file_path)}")
        self.refresh_git_status()
        return True

    def save_untitled_file(self, editor):
        project_dir = self.active_project_dir
        creating_project_context = False
        draft_content = editor.get_clean_code()
        if not project_dir or not os.path.isdir(project_dir):
            name, accepted = QInputDialog.getText(self, "Save Project", "Project name:", text="New Project")
            name = name.strip()
            if not accepted or not name:
                return False
            if name in (".", "..") or os.path.basename(name) != name or any(ch in name for ch in '<>:"/\\|?*'):
                QMessageBox.warning(self, "Save Project", "Choose a simple project name without path separators or reserved characters.")
                return False
            project_dir = os.path.join(self.default_projects_dir, name)
            if os.path.exists(project_dir):
                QMessageBox.information(self, "Project Already Exists", f"Using the existing project folder:\n{project_dir}")
            try:
                os.makedirs(os.path.join(project_dir, "src"), exist_ok=True)
                os.makedirs(os.path.join(project_dir, "assets"), exist_ok=True)
                readme_path = os.path.join(project_dir, "README.md")
                if not os.path.exists(readme_path):
                    with open(readme_path, "w", encoding="utf-8", newline="\n") as f:
                        f.write(f"# {name}\n\nA Python project created with PyForge.\n")
            except OSError as exc:
                QMessageBox.critical(self, "Save Project", f"Could not create project folder:\n{exc}")
                return False
            creating_project_context = True
        else:
            os.makedirs(project_dir, exist_ok=True)

        candidate = os.path.join(project_dir, "main.py")
        if os.path.exists(candidate):
            stem = "untitled"
            suffix = 1
            candidate = os.path.join(project_dir, f"{stem}.py")
            while os.path.exists(candidate):
                suffix += 1
                candidate = os.path.join(project_dir, f"{stem}_{suffix}.py")
        if creating_project_context:
            self.set_active_project(project_dir)
            self.show_drawer_page(self.files_page_index, "Projects")
            editor = self.new_tab(file_path=candidate, content=draft_content)
        else:
            editor.file_path = candidate
        return self.save_file()
    def save_file_as(self):
        editor = self.current_editor()
        if not editor:
            QMessageBox.information(self, "Save As", "Select a Python file tab before using Save As.")
            return False
        path, _ = QFileDialog.getSaveFileName(
            self, "Save File As", editor.file_path or "script.py", "Python Files (*.py);;All Files (*)"
        )
        if not path:
            return False
        source_content = editor.get_clean_code()
        for pane in self.all_tab_widgets():
            for index in range(pane.count()):
                other = pane.widget(index)
                other_path = getattr(other, "file_path", None)
                if other is not editor and other_path and os.path.normcase(os.path.abspath(other_path)) == os.path.normcase(os.path.abspath(path)):
                    QMessageBox.warning(self, "Save File As", "That file is already open in another tab.")
                    self.set_active_pane(pane)
                    pane.setCurrentIndex(index)
                    return False
        if not self.active_project_dir or not self.path_is_within(path, self.active_project_dir):
            if self.active_project_dir:
                answer = QMessageBox.question(
                    self, "Switch Project?",
                    f"Save As is outside the active project. Switch to the folder containing this file?\n{os.path.dirname(path)}",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return False
            self.set_active_project(os.path.dirname(os.path.abspath(path)))
            normalized_target = os.path.normcase(os.path.abspath(path))
            for pane in self.all_tab_widgets():
                for index in range(pane.count()):
                    other_path = getattr(pane.widget(index), "file_path", None)
                    if other_path and os.path.normcase(os.path.abspath(other_path)) == normalized_target:
                        QMessageBox.warning(self, "Save File As", "That file is already open in the destination project.")
                        self.set_active_pane(pane)
                        pane.setCurrentIndex(index)
                        return False
            self.new_tab(file_path=path, content=source_content)
            return self.save_file()
        editor.file_path = path
        return self.save_file()
    # --- Auto-Refresh, Execution, and Ruff Linting ---
    def on_editor_text_changed(self):
        editor = self.sender()
        if not isinstance(editor, CodeEditorTab):
            editor = self.current_editor()
        if editor:
            pane = self.pane_for_widget(editor)
            self.set_active_pane(pane)
            idx = pane.indexOf(editor)
            base = os.path.basename(editor.file_path) if editor.file_path else "untitled.py"
            if idx >= 0 and not pane.tabText(idx).endswith("*"):
                pane.setTabText(idx, f"{base}*")
        self.update_save_activity_button()
        self.debounce_timer.start()
        self.schedule_session_save()

    def on_debounce_trigger(self):
        editor = self.current_editor()
        if self.autosave_enabled and editor and editor.file_path and self.tab_is_dirty(self.tabs.currentIndex()):
            self.save_file()
        if editor and HAS_JEDI:
            editor.update_jedi_completions()
        if self.auto_lint_enabled:
            self.run_ruff_lint()
        self.save_workspace_session()
        if self.auto_refresh_enabled:
            self.run_current_script()
    def run_in_external_terminal(self):
        if not self.require_python():
            return
        editor = self.current_editor()
        if not editor:
            return
        if not editor.file_path or self.tab_is_dirty(self.tabs.currentIndex()):
            if not self.save_file():
                return
            editor = self.current_editor()
        script = os.path.abspath(editor.file_path)
        work_dir = self.active_project_dir
        if not work_dir or not os.path.isdir(work_dir):
            work_dir = os.path.dirname(script)
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(p for p in (work_dir, env.get("PYTHONPATH")) if p)
        command = [self.current_python(), "-c", EXTERNAL_RUNNER, script]
        flags = 0
        if os.name == "nt":
            flags = subprocess.CREATE_NEW_CONSOLE
        else:
            for terminal, option in (("x-terminal-emulator", "-e"), ("gnome-terminal", "--"),
                                     ("konsole", "-e"), ("xterm", "-e")):
                if shutil.which(terminal):
                    command = [terminal, option] + command
                    break
            else:
                QMessageBox.warning(self, "Run in Terminal", "No supported terminal program was found.")
                return
        try:
            subprocess.Popen(command, cwd=work_dir, env=env, creationflags=flags)
        except OSError as exc:
            QMessageBox.warning(self, "Run in Terminal", f"Could not open a terminal:\n{exc}")
            return
        self.status_label.setText("  Started in external terminal")

    def run_current_script(self):
        if not self.require_python():
            return
        editor = self.current_editor()
        if not editor:
            return

        if self.run_process.state() == QProcess.ProcessState.Running:
            self.run_process.kill()
            self.run_process.waitForFinished(1000)

        self.toggle_output(True)
        self.bottom_tabs.setCurrentIndex(0)
        self.run_console.clear()
        self.run_input.clear()
        self.run_stderr = ""
        self.run_stopped = False
        self.run_editor = editor
        self.status_label.setText("  Running...")

        work_dir = self.active_project_dir if self.active_project_dir and os.path.isdir(self.active_project_dir) else (
            os.path.dirname(os.path.abspath(editor.file_path)) if editor.file_path else os.getcwd()
        )
        work_dir = os.path.abspath(work_dir)
        dirty = False
        pane = self.pane_for_widget(editor)
        index = pane.indexOf(editor)
        if index >= 0:
            dirty = self.tab_is_dirty(index, pane)
        if editor.file_path and dirty and self.autosave_enabled:
            if not self.save_file():
                return
            dirty = False

        run_path = editor.file_path if editor.file_path and not dirty else None
        self.temp_run_file = None
        if run_path is None:
            try:
                os.makedirs(work_dir, exist_ok=True)
                fd, self.temp_run_file = tempfile.mkstemp(
                    prefix=".pyforge_tmp_run_", suffix=".py", dir=work_dir
                )
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as temp_file:
                    temp_file.write(editor.get_clean_code())
                run_path = self.temp_run_file
            except OSError as exc:
                self.status_label.setText(f"Could not prepare script: {exc}")
                if self.temp_run_file and os.path.exists(self.temp_run_file):
                    try:
                        os.remove(self.temp_run_file)
                    except OSError:
                        pass
                self.temp_run_file = None
                return

        process_env = QProcessEnvironment.systemEnvironment()
        python_path = process_env.value("PYTHONPATH")
        import_paths = []
        for import_path in (work_dir, self.active_project_dir):
            if import_path and os.path.isdir(import_path):
                normalized = os.path.normcase(os.path.abspath(import_path))
                if all(os.path.normcase(os.path.abspath(existing)) != normalized for existing in import_paths):
                    import_paths.append(import_path)
        if python_path:
            import_paths.extend(path for path in python_path.split(os.pathsep) if path)
        process_env.insert("PYTHONPATH", os.pathsep.join(import_paths))
        process_env.insert("PYTHONUNBUFFERED", "1")
        process_env.insert("PYTHONIOENCODING", "utf-8")
        self.last_temp_run_file = self.temp_run_file
        self.run_process.setProcessEnvironment(process_env)
        self.run_process.setWorkingDirectory(work_dir)
        self.run_process.start(self.current_python(), [run_path])

    def on_run_stderr(self):
        data = self.run_process.readAllStandardError()
        self.run_stderr = (self.run_stderr + data.data().decode("utf-8", errors="replace"))[-20000:]
        self.append_console(self.run_console, data)

    def update_stop_button(self):
        running = self.run_process.state() != QProcess.ProcessState.NotRunning
        building = self.build_process.state() != QProcess.ProcessState.NotRunning
        self.stop_btn.setEnabled(running or building)
        self.run_input.setEnabled(running)

    def stop_processes(self):
        if self.run_process.state() != QProcess.ProcessState.NotRunning:
            self.run_stopped = True
            self.run_process.kill()
        if self.build_process.state() != QProcess.ProcessState.NotRunning:
            self.build_steps = []
            self.build_process.kill()

    def send_run_input(self):
        if self.run_process.state() != QProcess.ProcessState.Running:
            return
        text = self.run_input.text()
        self.run_input.clear()
        self.run_console.moveCursor(QTextCursor.MoveOperation.End)
        self.run_console.insertPlainText(text + "\n")
        self.run_process.write((text + "\n").encode("utf-8"))

    def open_traceback_line(self, line_text):
        match = TRACEBACK_LINE.match(line_text)
        if not match:
            return
        path, row = match.group(1), int(match.group(2)) - 1
        editor = None
        if os.path.basename(path).startswith(".pyforge_tmp_run_"):
            # Unsaved code ran from a temporary file: go back to the tab it came from.
            if not self.last_temp_run_file or os.path.basename(path) != os.path.basename(self.last_temp_run_file):
                return
            for pane in self.all_tab_widgets():
                for index in range(pane.count()):
                    if pane.widget(index) is self.run_editor:
                        editor = self.run_editor
                        self.set_active_pane(pane)
                        pane.setCurrentIndex(index)
        elif os.path.isfile(path):
            self.open_file_path(path)
            current = self.current_editor()
            if current and current.file_path and os.path.samefile(current.file_path, path):
                editor = current
        if editor:
            editor.setCursorPosition(max(0, row), 0)
            editor.ensureLineVisible(max(0, row))
            editor.setFocus()

    # --- Find and Replace ---
    def show_find_dialog(self):
        if self.find_dialog is None:
            self.find_dialog = FindReplaceDialog(self)
        editor = self.current_editor()
        selected = editor.selectedText() if editor else ""
        if selected and "\n" not in selected:
            self.find_dialog.find_input.setText(selected)
        self.find_dialog.show()
        self.find_dialog.raise_()
        self.find_dialog.activateWindow()
        self.find_dialog.find_input.setFocus()
        self.find_dialog.find_input.selectAll()

    def find_next(self):
        if self.find_dialog is None or not self.find_dialog.find_input.text():
            self.show_find_dialog()
        else:
            self.find_dialog.find_next()

    # --- Build EXE ---
    def build_executable(self):
        if not self.require_python():
            return
        if self.build_process.state() != QProcess.ProcessState.NotRunning:
            QMessageBox.information(self, "Build", "A build is already running.")
            return
        editor = self.current_editor()
        if not editor:
            QMessageBox.information(self, "Build", "Select the Python file that starts your program.")
            return
        if not editor.file_path or self.tab_is_dirty(self.tabs.currentIndex()):
            if not self.save_file():
                return
            editor = self.current_editor()
        script = os.path.abspath(editor.file_path)
        answer = QMessageBox.question(
            self, "Build", "Show a console window when the program runs?\n"
            "Choose Yes for programs that use print() or input(), No for GUI apps.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Cancel:
            return
        python = self.current_python()
        try:
            installed = subprocess.run(
                [python, "-c", "import PyInstaller"], capture_output=True, timeout=15, creationflags=NO_WINDOW
            ).returncode == 0
        except (OSError, subprocess.TimeoutExpired) as exc:
            QMessageBox.warning(self, "Build", f"Could not check the Python interpreter:\n{exc}")
            return
        steps = []
        if not installed:
            install = QMessageBox.question(self, "Build", "PyInstaller is needed. Install it now?")
            if install != QMessageBox.StandardButton.Yes:
                return
            steps.append([python, "-m", "pip", "install", "pyinstaller"])
        folder, filename = os.path.split(script)
        name = os.path.splitext(filename)[0]
        work = os.path.join(folder, "build")
        command = [python, "-m", "PyInstaller", "--onefile", "--noconfirm", "--name", name,
                   "--distpath", os.path.join(folder, "dist"), "--workpath", work, "--specpath", work]
        if answer == QMessageBox.StandardButton.No:
            command.append("--windowed")
        steps.append(command + [script])
        self.build_steps = steps
        self.build_output_path = os.path.join(folder, "dist", name + (".exe" if os.name == "nt" else ""))
        self.build_process.setWorkingDirectory(folder)
        self.build_log.clear()
        self.toggle_output(True)
        self.bottom_tabs.setCurrentWidget(self.build_log)
        self.status_label.setText("  Building...")
        self.start_next_build_step()

    def start_next_build_step(self):
        command = self.build_steps.pop(0)
        self.build_process.start(command[0], command[1:])

    def on_build_step_finished(self, exit_code, exit_status):
        if exit_status != QProcess.ExitStatus.NormalExit or exit_code != 0:
            self.build_steps = []
            self.status_label.setText("  Build failed or stopped")
        elif self.build_steps:
            self.start_next_build_step()
        else:
            self.status_label.setText("  Build finished")
            self.build_log.appendPlainText(f"\nYour program is here:\n{self.build_output_path}")

    def on_run_finished(self, exit_code=0, exit_status=QProcess.ExitStatus.NormalExit):
        self.status_label.setText("  Stopped" if self.run_stopped else "  Finished")
        if self.run_stopped:
            self.run_console.appendPlainText("[Stopped]")
        elif exit_code != 0:
            hint = explain_error(self.run_stderr)
            if hint:
                self.run_console.appendPlainText(f"\nIn plain English, {hint}")
                if 'File "' in self.run_stderr:
                    self.run_console.appendPlainText('Click a "File ..., line N" line above to jump there.')
        if self.temp_run_file and os.path.exists(self.temp_run_file):
            try:
                os.remove(self.temp_run_file)
            except OSError:
                pass
        self.temp_run_file = None

    def jump_to_problem(self, item):
        diagnostic = item.data(Qt.ItemDataRole.UserRole)
        if not diagnostic:
            return
        editor = getattr(self, "lint_target_editor", None) or self.current_editor()
        if not editor:
            return
        self.set_active_pane(self.pane_for_widget(editor))
        location = diagnostic.get("location", {})
        row = max(0, int(location.get("row", 1)) - 1)
        column = max(0, int(location.get("column", 1)) - 1)
        editor.setCursorPosition(row, column)
        editor.ensureLineVisible(row)
        editor.setFocus()
    def run_ruff_lint(self):
        if not self.auto_lint_enabled:
            return
        editor = self.current_editor()
        if not editor:
            return
        if self.lint_process.state() == QProcess.ProcessState.Running:
            self.lint_process.kill()

        self.lint_target_editor = editor
        self.lint_process.start(
            self.current_python(),
            ["-m", "ruff", "check", "--output-format=json", "-"]
        )
        self.lint_process.write(editor.get_clean_code().encode("utf-8"))
        self.lint_process.closeWriteChannel()

    def on_lint_finished(self):
        raw = self.lint_process.readAllStandardOutput().data().decode("utf-8", errors="replace")
        self.problems_list.clear()
        editor = getattr(self, "lint_target_editor", self.current_editor())
        if not raw.strip():
            if editor:
                editor.apply_lint_diagnostics([])
            return
        try:
            diagnostics = json.loads(raw)
            if editor:
                editor.apply_lint_diagnostics(diagnostics)
            for diagnostic in diagnostics:
                location = diagnostic.get("location", {})
                row = location.get("row", "?")
                code = diagnostic.get("code", "")
                message = diagnostic.get("message", "")
                item = QListWidgetItem(f"Line {row} [{code}]: {message}")
                item.setData(Qt.ItemDataRole.UserRole, diagnostic)
                self.problems_list.addItem(item)
        except json.JSONDecodeError:
            self.problems_list.addItem("Ruff returned invalid JSON output.")
    # --- Integrated Command Prompt ---
    def execute_terminal_command(self):
        command = self.term_input.text().strip()
        if not command:
            return
        self.term_input.clear()
        self.term_output.appendPlainText(f"> {command}")
        try:
            parts = shlex.split(command, posix=(os.name != "nt"))
            if os.name == "nt":
                parts = [part[1:-1] if len(part) >= 2 and part[0] == part[-1] and part[0] in "\"'" else part for part in parts]
        except ValueError as exc:
            self.term_output.appendPlainText(f"Parse error: {exc}")
            return
        if not parts:
            return
        self.term_process.setWorkingDirectory(self.repo_dir)
        command_name = os.path.basename(parts[0]).lower()
        if command_name == "cd":
            arguments = parts[1:]
            if os.name == "nt" and arguments and arguments[0].lower() == "/d":
                arguments = arguments[1:]
            destination = os.path.expanduser(arguments[0]) if arguments else os.path.expanduser("~")
            if not os.path.isabs(destination):
                destination = os.path.join(self.repo_dir, destination)
            destination = os.path.abspath(destination)
            if os.path.isdir(destination):
                self.set_active_project(destination)
                self.term_output.appendPlainText(f"Working directory: {destination}")
            else:
                self.term_output.appendPlainText(f"cd: directory not found: {destination}")
            return
        if command_name in ("pip", "pip.exe"):
            self.term_process.start(self.current_python(), ["-m", "pip"] + parts[1:])
        elif command_name in ("python", "python.exe", "python3", "python3.exe"):
            self.term_process.start(self.current_python(), parts[1:])
        elif os.name == "nt":
            self.term_process.start("cmd.exe", ["/c", command])
        else:
            self.term_process.start("/bin/sh", ["-c", command])
    # --- Integrated Package Manager ---
    def populate_available_packages(self, installed_names):
        self.pkg_search_results.clear()
        for name in self.featured_package_names:
            if name.lower().replace("_", "-") in installed_names:
                continue
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.pkg_search_results.addItem(item)
    def search_pypi(self):
        query = self.pkg_search_input.text().strip()
        if not query:
            return
        self.pkg_search_results.clear()
        self.pkg_status_label.setText("Looking up package on PyPI…")
        self.pkg_search_results.addItem("Searching PyPI...")
        self.search_worker = PyPISearchWorker(query)
        self.search_worker.results_ready.connect(self.display_search_results)
        self.search_worker.start()

    def display_search_results(self, results):
        installed_names = {
            self.installed_pkg_list.item(i).text().split("==", 1)[0].strip().lower().replace("_", "-")
            for i in range(self.installed_pkg_list.count())
        }
        self.populate_available_packages(installed_names)
        self.pkg_status_label.setText("Package lookup complete")
        for pkg in results:
            name = pkg.get("name", self.pkg_search_input.text().strip())
            normalized_name = name.lower().replace("_", "-")
            if normalized_name in installed_names:
                self.package_tabs.setCurrentIndex(1)
                continue
            item = QListWidgetItem(f"{name} ({pkg.get('version', '')}) — {pkg.get('summary', '')}")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.pkg_search_results.insertItem(0, item)
            self.package_tabs.setCurrentIndex(0)
    def set_pip_busy(self, busy, message=None):
        self.install_btn.setEnabled(not busy)
        self.uninstall_btn.setEnabled(not busy)
        self.pkg_status_label.setText(message or ("Working..." if busy else "Ready"))

    def install_selected_package(self):
        if self.pip_process.state() == QProcess.ProcessState.Running:
            return
        item = self.pkg_search_results.currentItem()
        pkg_name = item.data(Qt.ItemDataRole.UserRole) if item else self.pkg_search_input.text().strip()
        if not pkg_name:
            return
        self.pkg_log.appendPlainText(f"Installing {pkg_name} into {self.current_python()}...")
        self.set_pip_busy(True, f"Installing {pkg_name}…")
        self.pip_process.start(self.current_python(), ["-m", "pip", "install", pkg_name])

    def uninstall_selected_package(self):
        if self.pip_process.state() == QProcess.ProcessState.Running:
            return
        item = self.installed_pkg_list.currentItem()
        if not item:
            return
        pkg_name = item.text().split("==", 1)[0].strip()
        self.pkg_log.appendPlainText(f"Uninstalling {pkg_name}...")
        self.set_pip_busy(True, f"Uninstalling {pkg_name}…")
        self.pip_process.start(self.current_python(), ["-m", "pip", "uninstall", "-y", pkg_name])

    def on_pip_started(self):
        self.set_pip_busy(True, "pip is running…")

    def on_pip_error(self, error):
        self.set_pip_busy(False, f"pip failed: {error}")
        self.pkg_log.appendPlainText(f"pip process error: {error}")
    def on_pip_finished(self, *_args):
        self.set_pip_busy(False, "Refreshing installed packages…")
        self.refresh_installed_packages()

    def refresh_installed_packages(self):
        if self.package_worker and self.package_worker.isRunning():
            return
        self.pkg_status_label.setText("Loading installed packages…")
        self.package_worker = SubprocessWorker(
            [self.current_python(), "-m", "pip", "list", "--format=freeze"], parent=self
        )
        self.package_worker.completed.connect(self.on_packages_loaded)
        self.package_worker.start()

    def on_packages_loaded(self, result):
        stdout, stderr, return_code, error = result
        self.installed_pkg_list.clear()
        installed_names = set()
        if error or return_code != 0:
            self.installed_pkg_list.addItem(f"Error loading packages: {error or stderr.strip()}")
            self.pkg_status_label.setText("Package refresh failed")
            return
        for line in stdout.splitlines():
            if line.strip():
                self.installed_pkg_list.addItem(line.strip())
                installed_names.add(line.split("==", 1)[0].strip().lower().replace("_", "-"))
        self.populate_available_packages(installed_names)
        self.pkg_status_label.setText(f"{len(installed_names)} installed packages")
    def closeEvent(self, event):
        for pane in self.all_tab_widgets():
            for index in range(pane.count()):
                if self.tab_is_dirty(index, pane) and not self.ask_save_tab(index, pane):
                    event.ignore()
                    return
        self.session_timer.stop()
        self.save_workspace_session()
        self.debounce_timer.stop()
        for process in (self.run_process, self.lint_process, self.term_process, self.pip_process,
                        self.git_process, self.build_process):
            if process.state() == QProcess.ProcessState.Running:
                process.kill()
                process.waitForFinished(1000)
        for worker in (self.git_status_worker, self.package_worker, self.remote_worker):
            if worker and worker.isRunning():
                worker.wait(11000)
        if self.temp_run_file and os.path.exists(self.temp_run_file):
            try:
                os.remove(self.temp_run_file)
            except OSError:
                pass
            self.temp_run_file = None
        self.settings.setValue("theme", self.current_theme_name)
        self.settings.setValue("editor_font_family", self.editor_font_family)
        self.settings.setValue("editor_font_size", self.editor_font_size)
        self.settings.setValue("editor_tab_width", self.editor_tab_width)
        self.settings.setValue("auto_lint_enabled", self.auto_lint_enabled)
        self.settings.setValue("window_geometry", self.saveGeometry())
        self.settings.sync()
        event.accept()
    def append_console(self, widget, byte_array):
        text = byte_array.data().decode("utf-8", errors="replace")
        widget.moveCursor(QTextCursor.MoveOperation.End)
        widget.insertPlainText(text)
        widget.ensureCursorVisible()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    app = QApplication(sys.argv)
    icon_path = os.path.join(APP_RESOURCE_DIR, "assets", "app_icon.jpg")
    app.setWindowIcon(QIcon(icon_path))
    splash_path = os.path.join(APP_RESOURCE_DIR, "assets", "splash.jpg")
    splash_source = QPixmap(splash_path)
    if splash_source.isNull():
        splash_source = QPixmap(560, 300)
        splash_source.fill(QColor("#0d1117"))
    splash_pixmap = splash_source.scaled(
        QSize(560, 300), Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation
    )
    splash = QSplashScreen(splash_pixmap)
    splash.show()
    app.processEvents()
    ide = PythonIDE()
    try:
        import pyi_splash
        pyi_splash.close()
    except ImportError:
        pass
    ide.show()
    splash.finish(ide)
    sys.exit(app.exec())