# PyForge

**A lightweight, modern Python IDE built with PyQt6 and QScintilla.**
[Download PyForge.exe (v1.0.1)](https://github.com/pixel11542/PyForge/releases/download/v1.0.1/PyForge.exe)

<img width="1916" height="1198" alt="PyForge IDE Preview" src="https://github.com/user-attachments/assets/c2ba25fa-19f5-4fc3-95cc-fd08254a70c6" />

---

## Features
* **Smart Python Editor:** Multi-tab code editor powered by QScintilla with syntax highlighting, code folding, auto-indent, and Jedi autocomplete (`Ctrl+Space`).
* **Live Linting & Diagnostics:** Real-time Ruff static analysis with clickable problem navigation.
* **Project Workspace & File Explorer:** Instant project creation in `Documents/PyForge/`, file/image importing, and built-in image previews.
* **Integrated Output & Terminal:** Full-width bottom console for running scripts, viewing tracebacks, and executing shell commands.
* **Built-In Package Manager:** Search PyPI, install, and uninstall packages directly from the sidebar.
* **Git & GitHub Integration:** Initialize repositories, inspect status, commit changes, configure remotes, and clone repos without leaving the editor.
* **Customizable Themes:** Switch between **GitHub Dark**, **IDLE Classic**, and **IDLE Dark**.

---
Quick Start (Windows)


Option 1: Standalone Executable (Recommended)

1. Click the [Download PyForge.exe (v1.0.1)](https://github.com/pixel11542/PyForge/releases/download/1.0.1/PyForge.exe) button above.
2. Run PyForge.exe (no installation required).
3. Select your installed Python interpreter from the top toolbar dropdown and start coding.

Option 2: Run from Source

``` bash
git clone https://github.com/pixel11542/PyForge.git
cd PyForge
pip install PyQt6 PyQt6-QScintilla jedi ruff
python editor.py
# Use code with caution.
```

Feedback & Bug Reports

Found a bug or have a feature idea? Open Help → Feedback... directly inside PyForge to send your report.
